# REST contract

All application routes use /api/v1. The API serves an interactive reference at /docs. Graph schema version 1 uses nodes with id, type, position and data (label and config), plus edges with id, source, target and optional sourceHandle.

## Getting started

Use [Swagger UI](http://127.0.0.1:8000/docs) or [OpenAPI JSON](http://127.0.0.1:8000/openapi.json). JSON keys below are case-sensitive. Register or sign in to receive a random session token. Use the Authorize control or send `Authorization: Bearer <access_token>`. Public operations are registration, login, health, readiness and the separately authenticated webhook.

| Method and path relative to /api/v1 | Body and result |
|---|---|
| POST /auth/register | email, display_name, password of 10–128 characters. 201 with access_token and token_type |
| POST /auth/login | email and password. 200 with the same token shape |
| GET /auth/me | id, email and display_name |
| POST /auth/logout | Revokes this token, 204 |
| GET /workflows | Owned workflows newest update first |
| POST /workflows | name, optional description and draft_definition. 201 with workflow |
| GET, PATCH, DELETE /workflows/{id} | Read, update supplied draft fields, or cascade delete with 204 |
| POST /workflows/{id}/validate | Returns order as an array of node IDs or 422 |
| POST /workflows/{id}/publish | Creates a numbered version, 201. Active triggers stay unchanged |
| GET /workflows/{id}/versions | Versions in descending number order |
| POST /workflows/{id}/activate | Publishes and enables. Webhooks also return a single-use display of path and secret |
| POST /workflows/{id}/deactivate | Disables current bindings, returns active false |
| POST /workflows/{id}/execute | Optional JSON object overrides manual payload. 202 with queued ID |
| GET /workflows/{id}/executions, GET /executions | Latest 100 summaries in scope |
| GET /executions/{id}, GET /executions/{id}/nodes | Snapshot and status, or list of node attempts |
| POST /executions/{id}/cancel | Cancels a queued or running job, 409 if already terminal |
| GET, POST /credentials | List metadata or create with name, provider (discord or openai) and secret. Returns id, provider and name |
| PATCH, DELETE /credentials/{id} | Replace name or secret, or remove with 204 |
| GET /templates, POST /templates/{id}/instantiate | List blueprints or create an editable copy, 201 |
| POST /webhooks/{token} | JSON object plus X-FlowForge-Secret header. 202 on an active match |
| GET /health, GET /ready | Process liveness or storage readiness |

## Example request and response

POST /api/v1/workflows with the following JSON.

```json
{
  "name": "Welcome",
  "draft_definition": {
    "schemaVersion": 1,
    "nodes": [
      {"id":"start","type":"manual_trigger","position":{"x":0,"y":0},"data":{"label":"Start","config":{"payload":{"name":"Ada"}}}},
      {"id":"map","type":"transform","position":{"x":280,"y":0},"data":{"label":"Greet","config":{"mapping":{"message":"Hi {{ trigger.name }}"}}}},
      {"id":"end","type":"output","position":{"x":560,"y":0},"data":{"label":"Show","config":{}}}
    ],
    "edges": [
      {"id":"a","source":"start","target":"map"},
      {"id":"b","source":"map","target":"end"}
    ]
  }
}
```

Read id from the 201 response. POST /api/v1/workflows/{id}/execute with `{"name":"Grace"}`. An illustrative 202 response is `{"id":"<run-id>","status":"QUEUED"}`. GET /api/v1/executions/{run-id}/nodes eventually includes an Output step whose output_data is `{"message":"Hi Grace"}`. Treat QUEUED and RUNNING as nonterminal. SUCCEEDED, FAILED and CANCELLED are terminal.

## Version 1 configuration

IDs contain 1–80 letters, digits, underscores or hyphens. Keep IDs stable when renaming nodes. The graph must be acyclic, have one trigger with no incoming edges and reach every node. A condition edge requires sourceHandle equal to the string true or false. Omit sourceHandle on other edges. For example, `{"id":"yes","source":"check","target":"notify","sourceHandle":"true"}`.

| Type | Config | Output |
|---|---|---|
| manual_trigger | payload object, optional | Payload or test override |
| webhook_trigger | Empty | body and query objects |
| schedule_trigger | cron and timezone, e.g. 0 9 * * * and Asia/Kolkata | scheduled_at |
| transform | mapping object, including nested values | Resolved object |
| condition | left, operator and right. Operators eq, ne, lt, lte, gt, gte, contains, exists | Unchanged input on matching port |
| merge | Empty | Active inputs by source ID |
| http_request | url, method, headers, query and body. Methods GET, POST, PUT, PATCH, DELETE | status and body |
| discord | credential_id and message | delivered |
| ai_summary | credential_id and text | summary |
| output | Empty | Incoming value |

Use an entire token such as `{{ nodes.fetch.output.body.items.0 }}` to retain a JSON type. Interpolate scalars into text using `Hello {{ input.name }}`. The trigger root always holds the start payload. Node outputs become available after success. A missing path fails the step except for an exists check. Null also fails the exists test. The resolver never evaluates code.

For Smart Notification, save a Discord credential, select it on Notify team, activate and copy the path and header. Send `{"urgent":false,"message":"Check status"}` to exercise the log branch. Setting urgent to true sends a real notification. Use a test channel. Provider request formats follow [Discord webhooks](https://docs.discord.com/developers/resources/webhook) and [OpenAI Responses](https://developers.openai.com/api/reference/resources/responses/methods/create).

Errors return a detail field. Common statuses are 400 for invalid JSON, 401 for invalid sessions, 404 for unavailable or foreign resources, 409 for conflicts, 413 for oversized bodies, 422 for validation errors, 429 for throttling and 503 for unavailable infrastructure. An example is `{"detail":"Workflow contains a cycle."}`.
