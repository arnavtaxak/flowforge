import { create } from "zustand";
import {
  addEdge,
  applyNodeChanges,
  applyEdgeChanges,
  type Node,
  type Edge,
  type Connection,
  type NodeChange,
  type EdgeChange,
  type XYPosition,
} from "@xyflow/react";
import { catalog } from "../features/editor/catalog";
type Block = Node<
  { label: string; config: Record<string, unknown> },
  string
> & { type: string };
export type Graph = { schemaVersion: 1; nodes: Block[]; edges: Edge[] };
type State = {
  nodes: Block[];
  edges: Edge[];
  selected?: string;
  dirty: boolean;
  load: (g: Graph) => void;
  add: (type: string, pos?: XYPosition) => void;
  connect: (c: Connection) => void;
  changeNodes: (c: NodeChange<Block>[]) => void;
  changeEdges: (c: EdgeChange[]) => void;
  edit: (id: string, data: Block["data"]) => void;
};
export const useEditor = create<State>((set) => ({
  nodes: [],
  edges: [],
  dirty: false,
  load: (g) => set({ ...g, dirty: false, selected: undefined }),
  add: (type, pos) =>
    set((s) => {
      const id = type + "-" + crypto.randomUUID().slice(0, 8),
        spec = catalog[type];
      const position = pos ?? { x: s.nodes.length * 260, y: 120 };
      return {
        nodes: [
          ...s.nodes,
          {
            id,
            type,
            position,
            data: { label: spec.label, config: structuredClone(spec.config) },
          },
        ],
        selected: id,
        dirty: true,
      };
    }),
  connect: (c) =>
    set((s) => ({
      edges: addEdge({ ...c, id: crypto.randomUUID() }, s.edges),
      dirty: true,
    })),
  changeNodes: (c) =>
    set((s) => ({
      nodes: applyNodeChanges(c, s.nodes),
      dirty: s.dirty || c.some((x) => ["position", "remove"].includes(x.type)),
    })),
  changeEdges: (c) =>
    set((s) => ({
      edges: applyEdgeChanges(c, s.edges),
      dirty: s.dirty || c.some((x) => x.type === "remove"),
    })),
  edit: (id, data) =>
    set((s) => ({
      nodes: s.nodes.map((n) => (n.id === id ? { ...n, data } : n)),
      dirty: true,
    })),
}));
export function serialize({ nodes, edges }: State): Graph {
  return {
    schemaVersion: 1,
    nodes: nodes.map(({ id, type, data, position }) => ({
      id,
      type,
      data,
      position,
    })),
    edges: edges.map(({ id, source, target, sourceHandle }) => ({
      id,
      source,
      target,
      sourceHandle,
    })),
  };
}
