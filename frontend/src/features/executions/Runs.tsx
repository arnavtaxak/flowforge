import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { Clock3, X } from "lucide-react";
import { api } from "../../services/api";
type Run = {
  id: string;
  status: string;
  workflow_id: string;
  created_at: string;
  started_at: string;
  finished_at: string;
  error_message: string;
  trigger_type: string;
};
export type Step = Run & {
  node_id: string;
  node_type: string;
  input_data: unknown;
  output_data: unknown;
  attempt_number: number;
};
function duration(run: Run) {
  return run.finished_at && run.started_at
    ? Date.parse(run.finished_at) - Date.parse(run.started_at) + " ms"
    : "—";
}
const running = (run?: Run) =>
  !!run && ["QUEUED", "RUNNING"].includes(run.status);
export function useRun(id?: string) {
  const result = useQuery({
    enabled: !!id,
    queryKey: ["run", id],
    queryFn: async () => {
      const job = await api<Run>("executions/" + id);
      const steps = await api<Step[]>("executions/" + id + "/nodes");
      return { job, steps };
    },
    refetchInterval: (q) => (running(q.state.data?.job) ? 700 : false),
  });
  return { ...result.data, error: result.error };
}
export function Status({ value }: { value: string }) {
  return <strong className={"status " + value}>{value}</strong>;
}
export function Log({ id, close }: { id: string; close?: () => void }) {
  const { job, steps, error } = useRun(id);
  return (
    <section className="log">
      {error?.message}
      {job && (
        <>
          <div className="flex gap-3 items-center">
            <h2>Execution</h2>
            <Status value={job.status} />
            {duration(job)}
            {running(job) && (
              <button
                onClick={() => api("executions/" + id + "/cancel", "POST")}
              >
                Cancel
              </button>
            )}
            <div className="grow" />
            <Link to={"/executions/" + id}>History</Link>
            {close && (
              <button aria-label="Close log" onClick={close}>
                <X />
              </button>
            )}
          </div>
          <span role="alert">{job.error_message}</span>
          {steps?.map((step) => (
            <details
              key={step.id}
              open={step.node_type === "output" || step.status === "FAILED"}
            >
              <summary>
                <Status value={step.status} /> {step.node_type} · {step.node_id}{" "}
                · Attempt {step.attempt_number} · {duration(step)}
              </summary>
              <span role="alert">{step.error_message}</span>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  Input<pre>{JSON.stringify(step.input_data, null, 2)}</pre>
                </div>
                <div>
                  Output<pre>{JSON.stringify(step.output_data, null, 2)}</pre>
                </div>
              </div>
            </details>
          ))}
        </>
      )}
    </section>
  );
}
export function Runs() {
  const { id } = useParams();
  const result = useQuery({
    queryKey: ["history"],
    queryFn: () => api<Run[]>("executions"),
    refetchInterval: 3000,
  });
  return (
    <>
      <header>
        <h1>Executions</h1>
      </header>
      {id && <Log id={id} />}
      {result.error?.message}
      {result.data?.length === 0 && <p>No runs yet.</p>}
      {result.data?.map((r) => (
        <article className="row" key={r.id}>
          <Link to={"/executions/" + r.id}>
            <Clock3 />
            {new Date(r.created_at).toLocaleString()}
          </Link>
          <span>
            {r.trigger_type} · {duration(r)}
          </span>
          <Status value={r.status} />
          <Link to={"/editor/" + r.workflow_id}>Open workflow</Link>
        </article>
      ))}
    </>
  );
}
