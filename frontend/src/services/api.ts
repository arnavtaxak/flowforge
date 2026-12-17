import { QueryClient } from "@tanstack/react-query";
export const cache = new QueryClient({
  defaultOptions: { queries: { retry: false } },
});
export async function api<T>(
  path: string,
  method = "GET",
  body?: unknown,
): Promise<T> {
  const token = sessionStorage.getItem("session");
  const res = await fetch("/api/v1/" + path, {
    method,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: "Bearer " + token } : {}),
    },
    body: JSON.stringify(body),
  });
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (
      res.status === 401 &&
      token &&
      sessionStorage.getItem("session") === token
    )
      endSession();
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : "Check the submitted fields",
    );
  }
  return data;
}
export function endSession() {
  sessionStorage.clear();
  cache.clear();
  location.assign("/login");
}
export type Workflow = {
  id: string;
  name: string;
  description: string;
  is_active: boolean;
  updated_at: string;
  draft_definition: { nodes: unknown[] };
};
