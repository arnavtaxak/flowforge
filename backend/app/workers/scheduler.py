import logging
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from croniter import croniter

from app.db.session import Session
from app.engine.graph.plan import Invalid
from app.models.entities import Execution, Login, Schedule, Version, Workflow, now
from app.services.jobs import finish, prepare, submit


def next_run(cron, zone, after):
    try:
        return (
            croniter(cron, after.astimezone(ZoneInfo(zone)))
            .get_next(datetime)
            .astimezone(timezone.utc)
        )
    except ValueError:
        raise Invalid("Schedule has no upcoming occurrence.") from None


def tick():
    instant = now()
    with Session() as db:
        # Lock only one due occurrence. Commit its advancement together with the execution.
        entry = (
            db.query(Schedule)
            .filter(Schedule.enabled.is_(True), Schedule.next_run_at <= instant)
            .order_by(Schedule.next_run_at)
            .with_for_update(skip_locked=True)
            .first()
        )
        if not entry:
            return False
        flow = db.get(Workflow, entry.workflow_id)
        if not flow or not flow.is_active:
            entry.enabled = False
            db.commit()
            return True
        payload = {"scheduled_at": entry.next_run_at.isoformat()}
        entry.next_run_at = next_run(entry.schedule_expression, entry.timezone, instant)
        job = prepare(
            db, flow, payload, db.get(Version, flow.active_version_id), "schedule"
        )
        submit(db, job)
        return True


def cleanup():
    with Session() as db:
        instant = now()
        deadline = instant - timedelta(
            seconds=int(os.getenv("RUN_TIMEOUT", "120")) + 60
        )
        for field, state in (
            (Execution.started_at, "RUNNING"),
            (Execution.created_at, "QUEUED"),
        ):
            for (id,) in (
                db.query(Execution.id)
                .filter(field < deadline, Execution.status == state)
                .all()
            ):
                finish(db, id, "FAILED", "Expired worker or queue lease.", (state,))
        db.query(Login).filter(Login.expires_at <= instant).delete()
        cutoff = instant - timedelta(
            days=max(1, int(os.getenv("RETENTION_DAYS", "14")))
        )
        db.query(Execution).filter(Execution.finished_at < cutoff).delete()
        db.commit()


if __name__ == "__main__":
    last = 0
    while True:
        try:
            if time.monotonic() - last > 30:
                cleanup()
                last = time.monotonic()
            if not tick():
                time.sleep(3)
            Path("/tmp/scheduler-heartbeat").touch()
        except Exception:
            logging.error("Scheduler iteration failed")
            time.sleep(5)
