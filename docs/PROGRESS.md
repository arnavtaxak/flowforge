# Verification log

## 0 · Repository and plan

Cloned public main at 0316cb4. Only README.md existed. No AGENTS.md. Git 2.55, Python 3.12, Node 24 and Docker Compose 5 available. Git Credential Manager lists the owner. GitHub CLI absent. Added the plan, architecture, API, study guide, decisions, license and Git exclusions. Check with git diff --check and git check-ignore .env. No runtime yet.

## 1 · Foundation

After 85e6319, added backend models, baseline migration, health routes, frontend build, scripts/setup.py and Compose. npm run build passed, one pytest passed, all four services healthy with docker compose up --build -d --wait and alembic check found no drift. Frontend is a shell.

## 2 · Accounts and workflows

After 3caa1ce, added core/auth, schemas, accounts and workflows routers, auth and Home components, API client and tests. python -m pytest passed 3 tests including expiry and isolation. npm run lint, test (1) and build passed. Draft editing follows.

## 3 · Visual editor

After 3460c0e, added editor catalog, canvas, settings, Zustand store and editor test. npm run lint, tsc --noEmit and both Vitest tests passed. Server execution and full browser checks follow.

## 4 · Graph validation

After 5b97cb9, added graph/plan.py, nodes/config.py, versions router and service, test_graph.py. 16 pytest cases passed including cycles, bad handles and publishing. Runtime values still need resolution.

## 5 · Data flow

After 88fb627, added engine/context, registry, executor and basic nodes. 24 pytest cases passed. test_engine checks typed mapping, missing references, invalid expressions and failed steps. Runs are still in-process.

## 6 · Background runs

After f300ab6, added jobs service, executions routes, worker, history and scripts/smoke.py. 25 pytest and 3 Vitest cases passed, lint and types passed. Compose smoke returned numeric 42 from Output. Hard crash cleanup follows with scheduling.

## 7 · Branches and network calls

After 9da84d8, added processing.py, transport.py and test_processing. 37 pytest passed. A real HTTPS GET inside Compose returned status 200 and todo ID 1. The transport requires public IPv4 and uncompressed responses.

## 8 · Protected integrations

After 02ae1d5, added vault service and UI, credential and trigger routes, action nodes and integration tests. 40 pytest and 3 Vitest passed plus lint/types. Provider responses mocked. No live messages or paid calls.

## 9 · Scheduling and templates

After 3dcf21d, added scheduler, template library, Settings and Compose scheduler service. 42 pytest, 3 Vitest, lint and types passed. Two scans consumed one due slot and copies were independent. Missed intervals coalesce.

## 10 · Security and browser verification

After b3646cd, added core/limits, Playwright journeys, workflow CI, UI improvements and a real editor screenshot. All six services healthy, 45 pytest, 4 Vitest, 2 Playwright passed. Ruff, ESLint, TypeScript and build passed. Local smoke returned 42. GitHub Actions verification and final guides follow.

## Acceptance checks

The [first CI run](https://github.com/arnavtaxak/flowforge/actions/runs/50041812934) passed on e16d3b5. Follow-up 76b1692 added draft and destination guards, lazy editor loading and scripts/live_checks.py. The [README](../README.md) contains the exact commands. Use git show --stat with any milestone ID for the file inventory.

| Check | Local observation |
|---|---|
| Backend | 47 pytest passed, Ruff clean. One Starlette deprecation warning about the test client HTTP dependency. |
| Frontend | 4 Vitest passed. ESLint, TypeScript and Vite build passed. |
| Browser | 2 Playwright journeys passed in headless Chrome, including account creation, connection gestures, save, reload, real execution, output history, cycle rejection and credential validation. |
| Compose | Six healthy containers. Alembic check reported no schema changes. The real worker returned numeric 42. |
| Live integrations | Data Fetcher completed a public HTTPS GET. A webhook rejected a missing secret and passed an authenticated payload to the worker. A real scheduler tick completed once during the check. |
| Provider tests | Discord and OpenAI used mocked responses. No user credentials, paid calls or messages. |
| Limits | No hosted environment, failover exercise, production load test, OAuth, PDF extraction, parallel executor or streaming. See [deployment](DEPLOYMENT.md). |

The repository is public with MIT approval. Follow the [Actions page](https://github.com/arnavtaxak/flowforge/actions/workflows/ci.yml) for the current revision.
