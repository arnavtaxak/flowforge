import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { api, cache, type Workflow } from "../services/api";
import { catalog } from "../features/editor/catalog";
import { ArrowRight } from "lucide-react";
export function Templates() {
  const navigate = useNavigate();
  const { data, error } = useQuery({
    queryKey: ["templates"],
    queryFn: () =>
      api<
        Array<{
          id: string;
          name: string;
          requires: string;
          description: string;
          draft_definition: { nodes: { type: string }[] };
        }>
      >("templates"),
  });
  return (
    <>
      <header>
        <h1>Templates</h1>
      </header>
      {error?.message}
      {data?.map((item) => (
        <section className="row" key={item.id}>
          <div>
            <div className="flex items-center gap-2 mb-3">
              {item.draft_definition.nodes.map((n, i) => {
                const { icon: Icon, color } = catalog[n.type];
                return <Icon key={i} style={{ color }} />;
              })}
            </div>
            <h2>{item.name}</h2>
            <p className="my-2">{item.description}</p>
            <span>
              {item.requires
                ? "Requires " + item.requires + " credentials"
                : "No credentials required"}
            </span>
          </div>
          <button
            onClick={async () => {
              const w = await api<Workflow>(
                "templates/" + item.id + "/instantiate",
                "POST",
              );
              cache.invalidateQueries({ queryKey: ["workflows"] });
              navigate("/editor/" + w.id);
            }}
          >
            Use template
            <ArrowRight />
          </button>
        </section>
      ))}
    </>
  );
}
export function Preferences() {
  const me = useQuery({
    queryKey: ["me"],
    queryFn: () => api<{ email: string; display_name: string }>("auth/me"),
  });
  return (
    <>
      <header>
        <h1>Settings</h1>
      </header>
      <h2>{me.data?.display_name}</h2>
      <p>{me.data?.email}</p>
      <label>
        Appearance
        <select
          defaultValue={localStorage.getItem("theme") || "light"}
          onChange={(e) => {
            document.documentElement.dataset.theme = e.target.value;
            localStorage.setItem("theme", e.target.value);
          }}
        >
          <option value="light">Light</option>
          <option value="dark">Dark</option>
        </select>
      </label>
    </>
  );
}
