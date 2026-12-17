import { it, expect } from "vitest";
import { useEditor, serialize } from "../src/stores/editor";
it("adds, configures and serializes connected nodes", () => {
  const { add, edit, connect } = useEditor.getState();
  add("manual_trigger");
  add("transform");
  const [a, b] = useEditor.getState().nodes;
  edit(b.id, { label: "Rename", config: { mapping: { a: 1 } } });
  connect({
    source: a.id,
    target: b.id,
    sourceHandle: null,
    targetHandle: null,
  });
  const graph = serialize(useEditor.getState());
  expect(graph.edges[0].target).toBe(b.id);
  expect(graph.nodes[1].data.label).toBe("Rename");
  expect(graph.nodes[1].data.config.mapping).toEqual({ a: 1 });
});
