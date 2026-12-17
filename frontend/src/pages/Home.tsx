import { useQuery } from "@tanstack/react-query";
import { Link, useNavigate, NavLink, Outlet } from "react-router-dom";
import {
  Settings,
  LayoutTemplate,
  KeyRound,
  History,
  Plus,
  Waypoints,
  LogOut,
  ArrowUpRight,
} from "lucide-react";
import { api, endSession, cache, type Workflow } from "../services/api";
import { Brand } from "../features/auth/Login";
import { useState } from "react";
export function Shell() {
  const me = useQuery({
    queryKey: ["me"],
    queryFn: () => api<{ display_name: string; email: string }>("auth/me"),
  });
  return (
    <div className="shell">
      <aside className="nav">
        <Brand />
        <NavLink to="/" end>
          <Waypoints />
          Workflows
        </NavLink>
        <NavLink to="/executions">
          <History />
          Executions
        </NavLink>
        <NavLink to="/credentials">
          <KeyRound />
          Credentials
        </NavLink>
        <NavLink to="/templates">
          <LayoutTemplate />
          Templates
        </NavLink>
        <NavLink to="/settings">
          <Settings />
          Settings
        </NavLink>
        <div className="mt-auto">{me.data?.display_name}</div>
        <button
          className="plain"
          onClick={() => api("auth/logout", "POST").then(endSession)}
        >
          <LogOut />
          Sign out
        </button>
      </aside>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
export function Home() {
  const { data, error } = useQuery({
    queryKey: ["workflows"],
    queryFn: () => api<Workflow[]>("workflows"),
  });
  const [filter, set] = useState("");
  const navigate = useNavigate();
  return (
    <>
      <header>
        <h1>Workflows</h1>
        <button
          className="primary"
          onClick={async () => {
            const flow = await api<Workflow>("workflows", "POST", {
              name: "Untitled workflow",
            });
            cache.invalidateQueries({ queryKey: ["workflows"] });
            navigate("/editor/" + flow.id);
          }}
        >
          <Plus />
          New workflow
        </button>
      </header>
      <input
        aria-label="Search workflows"
        placeholder="Search workflows…"
        value={filter}
        onChange={(e) => set(e.target.value)}
      />
      {error?.message}
      {data?.length === 0 && (
        <p className="empty">
          Create your first workflow to start connecting nodes.
        </p>
      )}
      {data
        ?.filter((w) => w.name.toLowerCase().includes(filter.toLowerCase()))
        .map((w) => (
          <article className="row" key={w.id}>
            <Link className="grow" to={"/editor/" + w.id}>
              <Waypoints />
              {w.name}
              <ArrowUpRight />
            </Link>
            <span>
              {w.is_active ? "Active" : "Draft"} ·{" "}
              {w.draft_definition.nodes.length} nodes
            </span>
            <button
              onClick={async () => {
                if (
                  confirm("Delete this workflow and its execution history?")
                ) {
                  await api("workflows/" + w.id, "DELETE");
                  cache.invalidateQueries({ queryKey: ["workflows"] });
                }
              }}
            >
              Delete
            </button>
          </article>
        ))}
    </>
  );
}
