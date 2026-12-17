import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { api, cache } from "../../services/api";
type Credential = { id: string; name: string; provider: string };
export function useCredentials() {
  return useQuery({
    queryKey: ["credentials"],
    queryFn: () => api<Credential[]>("credentials"),
  });
}
export function Vault() {
  const { data, error } = useCredentials();
  const [message, set] = useState("");
  const [edit, select] = useState<Credential>();
  const refresh = () => cache.invalidateQueries({ queryKey: ["credentials"] });
  return (
    <>
      <header>
        <h1>Credentials</h1>
      </header>
      <p>Stored secrets are encrypted. You can replace a value at any time.</p>
      {data?.map((item) => (
        <article className="row" key={item.id}>
          <strong>{item.name}</strong>
          <span>{item.provider}</span>
          <button onClick={() => select(item)}>Edit</button>
          <button
            onClick={async () => {
              if (confirm("Delete credential? Connected actions will fail.")) {
                await api("credentials/" + item.id, "DELETE");
                select(undefined);
                refresh();
              }
            }}
          >
            Delete
          </button>
        </article>
      ))}
      <form
        key={edit?.id ?? "new"}
        className="max-w-md mt-10"
        onSubmit={async (e) => {
          e.preventDefault();
          const form = e.currentTarget,
            body = Object.fromEntries(new FormData(form));
          if (!body.secret) delete body.secret;
          try {
            await api(
              edit ? "credentials/" + edit.id : "credentials",
              edit ? "PATCH" : "POST",
              body,
            );
            form.reset();
            select(undefined);
            set("");
            refresh();
          } catch (err) {
            set((err as Error).message);
          }
        }}
      >
        <h2>{edit ? "Update credential" : "Add credential"}</h2>
        <label>
          Name
          <input name="name" defaultValue={edit?.name} required />
        </label>
        <label>
          Provider
          <select
            disabled={!!edit}
            name="provider"
            defaultValue={edit?.provider}
          >
            <option value="discord">Discord webhook URL</option>
            <option value="openai">OpenAI API key</option>
          </select>
        </label>
        <label>
          Secret
          <input
            name="secret"
            type="password"
            autoComplete="new-password"
            placeholder={edit ? "Leave blank to keep existing value" : ""}
            required={!edit}
          />
        </label>
        <p role="alert">{message || error?.message}</p>
        <button className="primary">Save credential</button>
        {edit && (
          <button onClick={() => select(undefined)} type="button">
            Cancel
          </button>
        )}
      </form>
    </>
  );
}
