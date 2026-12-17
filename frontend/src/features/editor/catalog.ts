import {
  MousePointerClick,
  Webhook,
  Clock,
  Globe,
  Braces,
  Split,
  Merge,
  Send,
  Sparkles,
  Terminal,
  type LucideIcon,
} from "lucide-react";
type Spec = {
  label: string;
  group: string;
  icon: LucideIcon;
  color: string;
  config: Record<string, unknown>;
  help: string;
};
export const catalog: Record<string, Spec> = {
  manual_trigger: {
    label: "Manual trigger",
    group: "Triggers",
    icon: MousePointerClick,
    color: "#6149df",
    config: { payload: { name: "World" } },
    help: "Start with a JSON object when you press Test run.",
  },
  webhook_trigger: {
    label: "Webhook trigger",
    group: "Triggers",
    icon: Webhook,
    color: "#9345c9",
    config: {},
    help: "Activate to generate an endpoint and secret.",
  },
  schedule_trigger: {
    label: "Schedule trigger",
    group: "Triggers",
    icon: Clock,
    color: "#8360cc",
    config: { cron: "0 9 * * *", timezone: "UTC" },
    help: "Five-field cron expression and IANA time zone.",
  },
  http_request: {
    label: "HTTP request",
    group: "Processing",
    icon: Globe,
    color: "#2176ce",
    config: {
      method: "GET",
      url: "https://jsonplaceholder.typicode.com/todos/1",
      headers: {},
      query: {},
      body: null,
    },
    help: "Public HTTP or HTTPS on standard ports. No redirects or secrets.",
  },
  transform: {
    label: "Transform data",
    group: "Processing",
    icon: Braces,
    color: "#0a927e",
    config: { mapping: { greeting: "Hello, {{ trigger.name }}!" } },
    help: "Map fields using JSON and variable paths.",
  },
  condition: {
    label: "Condition",
    group: "Processing",
    icon: Split,
    color: "#cd7811",
    config: { left: "{{ input.value }}", operator: "eq", right: true },
    help: "The matching output passes the original input.",
  },
  merge: {
    label: "Merge",
    group: "Processing",
    icon: Merge,
    color: "#167b98",
    config: {},
    help: "Collect active inputs by source ID.",
  },
  discord: {
    label: "Discord",
    group: "Actions",
    icon: Send,
    color: "#5262db",
    config: { credential_id: "", message: "{{ input.message }}" },
    help: "Send text using a saved Discord webhook.",
  },
  ai_summary: {
    label: "AI summarizer",
    group: "Actions",
    icon: Sparkles,
    color: "#b84e93",
    config: { credential_id: "", text: "{{ input.text }}" },
    help: "Summarize with an OpenAI API key.",
  },
  output: {
    label: "Output",
    group: "Actions",
    icon: Terminal,
    color: "#39485c",
    config: {},
    help: "Inspect the incoming data in the execution log.",
  },
};
