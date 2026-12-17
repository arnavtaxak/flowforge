import { Log, useRun, type Step } from "../executions/Runs";
import { createContext, useContext } from "react";
import { useCredentials } from "../credentials/Vault";
import { Play } from "lucide-react";
const Steps = createContext<Step[]>([]);
import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import {
  ReactFlowProvider,
  ReactFlow,
  Handle,
  Background,
  Controls,
  MiniMap,
  Position,
  useReactFlow,
  type NodeProps,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import {
  ArrowLeft,
  GripVertical,
  Search,
  Save,
  Trash2,
  Waypoints,
  PanelLeft,
  PanelRight,
} from "lucide-react";
import { catalog } from "./catalog";
import { useEditor, serialize, type Graph } from "../../stores/editor";
import { api, cache } from "../../services/api";
import "./editor.css";

function Card({ type, id, data }: NodeProps) {
  const spec = catalog[type],
    selected = useEditor((s) => s.selected === id);
  const state = useContext(Steps)
    .filter((n) => n.node_id === id)
    .at(-1)?.status;
  const Icon = spec.icon;
  return (
    <div
      className={
        "blockNode " + (selected ? "chosen" : "") + " " + (state ?? "")
      }
    >
      {spec.group !== "Triggers" && (
        <Handle type="target" position={Position.Left} />
      )}
      <i style={{ color: spec.color, background: spec.color + "15" }}>
        <Icon />
      </i>
      <div className="min-w-0">
        <b>{String(data.label)}</b>
        <small>{state ?? spec.label}</small>
      </div>
      {type === "condition" ? (
        ["true", "false"].map((port, i) => (
          <Handle
            key={port}
            id={port}
            type="source"
            position={Position.Right}
            style={{ top: i ? "73%" : "27%" }}
          >
            <small>{port}</small>
          </Handle>
        ))
      ) : (
        <Handle type="source" position={Position.Right} />
      )}
    </div>
  );
}
const nodeTypes = Object.fromEntries(
  Object.keys(catalog).map((k) => [k, Card]),
);
function Palette() {
  const [q, set] = useState("");
  const { fitView } = useReactFlow();
  return (
    <aside className="palette">
      <h2>Node library</h2>
      <div className="search">
        <Search />
        <input
          placeholder="Search nodes"
          value={q}
          onChange={(e) => set(e.target.value)}
        />
      </div>
      {["Triggers", "Processing", "Actions"].map((group) => (
        <section key={group}>
          <h3>{group}</h3>
          {Object.entries(catalog)
            .filter(
              ([, v]) =>
                v.group === group &&
                v.label.toLowerCase().includes(q.toLowerCase()),
            )
            .map(([type, { icon: Icon, label, color }]) => (
              <button
                draggable
                key={type}
                onDragStart={(e) =>
                  e.dataTransfer.setData("application/forge", type)
                }
                onClick={() => {
                  useEditor.getState().add(type);
                  setTimeout(() => fitView({ duration: 250, maxZoom: 1 }), 70);
                }}
              >
                <i style={{ color, background: color + "14" }}>
                  <Icon />
                </i>
                {label}
                <GripVertical className="ml-auto opacity-35" />
              </button>
            ))}
        </section>
      ))}
    </aside>
  );
}

const choices: Record<string, string[]> = {
  method: ["GET", "POST", "PUT", "PATCH", "DELETE"],
  operator: ["eq", "ne", "gt", "gte", "lt", "lte", "contains", "exists"],
};
function Settings() {
  const s = useEditor(),
    node = s.nodes.find((n) => n.id === s.selected);
  const step = useContext(Steps)
    .filter((n) => n.node_id === node?.id)
    .at(-1);
  const vault = useCredentials();
  const { deleteElements } = useReactFlow();
  if (!node)
    return (
      <aside className="settings">
        <h2>Inspector</h2>
        <div className="empty">Select a node to edit its settings.</div>
      </aside>
    );
  const { data, id, type } = node;
  const config = { ...catalog[type].config, ...data.config };
  const fields = Object.keys(config);
  const parents = new Set([id]);
  for (const key of parents)
    for (const edge of s.edges)
      if (edge.target === key) parents.add(edge.source);
  parents.delete(id);
  const variables = [
    "trigger",
    "input",
    ...Array.from(parents, (n) => "nodes." + n + ".output"),
  ];
  return (
    <aside className="settings" key={id}>
      <div className="flex justify-between items-center">
        <h2>Node settings</h2>
        <button
          aria-label="Remove node"
          className="plain"
          onClick={() => deleteElements({ nodes: [node] })}
        >
          <Trash2 />
        </button>
      </div>
      <p>{catalog[type].help}</p>
      {type === "http_request" && (
        <p>
          Allowed headers include Accept, Content-Type, Accept-Language,
          User-Agent and If-None-Match.
        </p>
      )}
      <label>
        Node name
        <input
          value={data.label}
          onChange={(e) => s.edit(id, { ...data, label: e.target.value })}
        />
      </label>
      {fields.map((k) => {
        const change = (val: unknown) =>
          s.edit(id, { ...data, config: { ...config, [k]: val } });
        const json = [
          "mapping",
          "payload",
          "right",
          "body",
          "headers",
          "query",
        ].includes(k);
        return (
          <label key={k}>
            {k.replace("_", " ")}
            {json ? " (JSON)" : ""}
            {k === "credential_id" ? (
              <select
                value={String(config[k])}
                onChange={(e) => change(e.target.value)}
              >
                <option value="">Select a credential</option>
                {vault.data
                  ?.filter(
                    (c) =>
                      c.provider ===
                      (type === "discord" ? "discord" : "openai"),
                  )
                  .map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
              </select>
            ) : choices[k] ? (
              <select
                value={String(config[k])}
                onChange={(e) => change(e.target.value)}
              >
                {choices[k].map((c) => (
                  <option key={c}>{c}</option>
                ))}
              </select>
            ) : json ? (
              <textarea
                rows={5}
                spellCheck={false}
                defaultValue={JSON.stringify(config[k], null, 2)}
                onChange={(e) => {
                  try {
                    change(JSON.parse(e.target.value));
                    e.target.setCustomValidity("");
                  } catch {
                    e.target.setCustomValidity("Enter valid JSON");
                  }
                }}
              />
            ) : (
              <input
                value={String(config[k])}
                onChange={(e) => change(e.target.value)}
              />
            )}
          </label>
        );
      })}
      {catalog[type].group !== "Triggers" && (
        <>
          <h3>Input variables</h3>
          <p>Copy a path and add a field, like input.name.</p>
          {variables.map((v) => (
            <button
              className="variable"
              key={v}
              onClick={() => navigator.clipboard.writeText("{{ " + v + " }}")}
            >
              {"{{ " + v + " }}"}
            </button>
          ))}
        </>
      )}
      {step && (
        <>
          <h3>Output preview</h3>
          <pre>{JSON.stringify(step.output_data, null, 2)}</pre>
        </>
      )}
    </aside>
  );
}
type Detail = {
  id: string;
  name: string;
  draft_definition: Graph;
  is_active: boolean;
};
function Workspace({ flow }: { flow: Detail }) {
  const s = useEditor(),
    { screenToFlowPosition, fitView } = useReactFlow();
  useEffect(() => {
    if (!s.dirty) return;
    function warn(e: BeforeUnloadEvent) {
      e.preventDefault();
      e.returnValue = true;
    }
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [s.dirty]);
  const [active, activate] = useState(flow.is_active);
  const [hook, showHook] = useState<{ path: string; secret: string }>();
  const [job, setJob] = useState<string>();
  const { steps } = useRun(job);
  const [name, rename] = useState(flow.name),
    [message, notify] = useState(""),
    [busy, setBusy] = useState(false);
  const [left, toggleLeft] = useState(innerWidth > 960),
    [right, toggleRight] = useState(innerWidth > 960);
  useEffect(() => {
    useEditor.getState().load(flow.draft_definition);
    setTimeout(() => fitView({ maxZoom: 1 }), 100);
  }, [flow.id, fitView]);
  async function save() {
    const invalid =
      document.querySelector<HTMLTextAreaElement>("textarea:invalid");
    if (invalid) {
      invalid.reportValidity();
      return false;
    }
    setBusy(true);
    notify("");
    try {
      await api("workflows/" + flow.id, "PATCH", {
        name,
        draft_definition: serialize(s),
      });
      cache.invalidateQueries({ queryKey: ["workflows"] });
      if (useEditor.getState() === s) useEditor.setState({ dirty: false });
      return true;
    } catch (e) {
      notify((e as Error).message);
      return false;
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="editor">
      <div className="bar">
        <Link
          onClick={(e) => {
            if (s.dirty && !confirm("Discard unsaved changes?"))
              e.preventDefault();
          }}
          aria-label="Back to workflows"
          to="/"
        >
          <ArrowLeft />
        </Link>
        <Waypoints className="text-violet-600" />
        <input
          aria-label="Workflow name"
          value={name}
          onChange={(e) => {
            rename(e.target.value);
            useEditor.setState({ dirty: true });
          }}
        />
        <small
          title={
            active
              ? "Changes stay in draft until you deactivate and activate again."
              : "Draft workflow"
          }
        >
          {s.dirty ? "Unsaved" : "Saved"}
        </small>
        <div className="grow" />
        <button
          aria-pressed={active}
          disabled={busy}
          onClick={async () => {
            if (!active && !(await save())) return;
            try {
              const info = await api<{
                active: boolean;
                path: string;
                secret: string;
              }>(
                "workflows/" + flow.id + (active ? "/deactivate" : "/activate"),
                "POST",
              );
              activate(info.active);
              showHook(info.path ? info : undefined);
              cache.invalidateQueries({ queryKey: ["workflows"] });
            } catch (e) {
              notify((e as Error).message);
            }
          }}
        >
          <span
            className={
              "size-2 rounded-full " +
              (active ? "bg-emerald-500" : "bg-gray-400")
            }
          />
          {active ? "Deactivate" : "Activate"}
        </button>
        <button
          disabled={busy}
          onClick={async () => {
            if (await save()) {
              try {
                await api("workflows/" + flow.id + "/validate", "POST");
                notify("Workflow valid.");
              } catch (e) {
                notify((e as Error).message);
              }
            }
          }}
        >
          Validate
        </button>
        <button disabled={busy} onClick={save}>
          <Save />
          Save
        </button>
        <button
          className="primary"
          disabled={busy}
          onClick={async () => {
            if (await save()) {
              try {
                setJob(
                  (
                    await api<{ id: string }>(
                      "workflows/" + flow.id + "/execute",
                      "POST",
                    )
                  ).id,
                );
              } catch (e) {
                notify((e as Error).message);
              }
            }
          }}
        >
          <Play />
          Test run
        </button>
      </div>
      {hook && (
        <section className="p-4">
          <h2>Copy these details now</h2>Send JSON using POST with this header.
          Deactivate and activate again to rotate both values.
          <pre>
            {location.origin +
              hook.path +
              "\nX-FlowForge-Secret: " +
              hook.secret}
          </pre>
          <button onClick={() => showHook(undefined)}>Dismiss</button>
        </section>
      )}
      {message && (
        <div role={message === "Workflow valid." ? "status" : "alert"}>
          {message}
        </div>
      )}
      <Steps.Provider value={steps ?? []}>
        <div className="studio">
          {left && <Palette />}
          <div
            className="canvas"
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              const type = e.dataTransfer.getData("application/forge");
              if (Object.hasOwn(catalog, type))
                s.add(
                  type,
                  screenToFlowPosition({
                    x: e.clientX - 90,
                    y: e.clientY - 35,
                  }),
                );
            }}
          >
            <ReactFlow
              nodes={s.nodes}
              edges={s.edges}
              onNodesChange={s.changeNodes}
              onEdgesChange={s.changeEdges}
              onConnect={s.connect}
              nodeTypes={nodeTypes}
              onNodeClick={(_, n) => {
                useEditor.setState({ selected: n.id });
                toggleRight(true);
              }}
              onPaneClick={() => useEditor.setState({ selected: undefined })}
              snapToGrid
              snapGrid={[10, 10]}
              minZoom={0.15}
              fitView
            >
              <Background gap={20} size={1.3} color="#bdc4d3" />
              <Controls />
              <MiniMap
                pannable
                zoomable
                nodeColor={(n) => catalog[n.type!]?.color}
              />
            </ReactFlow>
            {!s.nodes.length && (
              <div className="hint">
                <h2>Start with a trigger</h2>Click or drag a node from the
                library.
              </div>
            )}
            <button
              aria-label="Toggle library"
              className="absolute top-3 left-3"
              onClick={() => {
                toggleLeft(!left);
                if (innerWidth <= 960) toggleRight(false);
              }}
            >
              <PanelLeft />
            </button>
            <button
              aria-label="Toggle inspector"
              className="absolute top-3 right-3"
              onClick={() => {
                toggleRight(!right);
                if (innerWidth <= 960) toggleLeft(false);
              }}
            >
              <PanelRight />
            </button>
          </div>
          {right && <Settings />}
        </div>
      </Steps.Provider>
      {job && <Log id={job} close={() => setJob(undefined)} />}
    </main>
  );
}
export function Editor() {
  const { id } = useParams();
  const { data, error } = useQuery({
    queryKey: ["workflow", id],
    queryFn: () => api<Detail>("workflows/" + id),
    gcTime: 0,
    refetchOnWindowFocus: false,
  });
  return data ? (
    <ReactFlowProvider>
      <Workspace key={id} flow={data} />
    </ReactFlowProvider>
  ) : (
    <p>{error?.message ?? "Loading workflow…"}</p>
  );
}
