import os

from celery import Celery
from sqlalchemy import update

from app.db.session import Session
from app.engine.context.values import Context, Failure, redact
from app.engine.executor.run import execute
from app.engine.graph.plan import validate
from app.models.entities import Execution, Step, Workflow, now
from app.schemas.contracts import Graph
from app.services.jobs import finish
from app.services.vault import reveal

queue = Celery("forge", broker=os.getenv("REDIS_URL", "redis://localhost:6379/0"))
limit = int(os.getenv("RUN_TIMEOUT", "120"))
queue.conf.update(
    task_ignore_result=True,
    worker_prefetch_multiplier=1,
    task_time_limit=limit + 10,
    task_soft_time_limit=limit,
    broker_transport_options={"max_retries": 1, "socket_connect_timeout": 2},
)


class Cancelled(Exception):
    pass


def record(id, node, attempt, status, inputs, output, error):
    with Session.begin() as db:
        job = db.get(Execution, id, with_for_update=True)
        if not job or job.status != "RUNNING":
            raise Cancelled()
        step = (
            db.query(Step)
            .filter_by(execution_id=id, node_id=node.id, attempt_number=attempt)
            .first()
        )
        if not step:
            step = Step(
                execution_id=id,
                node_id=node.id,
                node_type=node.type,
                attempt_number=attempt,
            )
            db.add(step)
        step.status = status
        step.error_message = error
        if status == "RUNNING":
            step.started_at = now()
            step.input_data = redact(inputs)
        else:
            step.finished_at = now()
            step.output_data = redact(output)


@queue.task
def run(id):
    with Session.begin() as db:
        claimed = db.execute(
            update(Execution)
            .where(Execution.id == id, Execution.status == "QUEUED")
            .values(status="RUNNING", started_at=now())
        ).rowcount
        if not claimed:
            return
    try:
        with Session() as db:
            job = db.get(Execution, id)
            owner = db.get(Workflow, job.workflow_id).user_id
            plan = validate(Graph.model_validate(job.definition_snapshot))
            context = Context(
                id,
                job.trigger_payload,
                credential=lambda key, provider: reveal(owner, key, provider),
                metadata={"owner": owner, "trigger_type": job.trigger_type},
            )
        execute(plan, context, lambda *args: record(id, *args))
    except Cancelled:
        return
    except Exception as err:
        with Session() as db:
            finish(
                db,
                id,
                "FAILED",
                str(err) if isinstance(err, Failure) else "Worker failed or timed out.",
            )
    else:
        with Session() as db:
            finish(db, id, "SUCCEEDED")
