// @vitest-environment jsdom
import { it, expect, vi } from "vitest";
import { api } from "../src/services/api";
it("saves the draft and surfaces validation errors", async () => {
  const http = vi
    .fn()
    .mockResolvedValueOnce(new Response("{}"))
    .mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "Workflow contains a cycle." }), {
        status: 422,
      }),
    );
  vi.stubGlobal("fetch", http);
  await api("workflows/demo", "PATCH", { name: "New name" });
  expect(http).toHaveBeenCalledWith(
    "/api/v1/workflows/demo",
    expect.objectContaining({ method: "PATCH", body: '{"name":"New name"}' }),
  );
  await expect(api("workflows/demo/execute", "POST")).rejects.toThrow("cycle");
  vi.unstubAllGlobals();
});
