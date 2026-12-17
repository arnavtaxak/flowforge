# FlowForge

[![FlowForge CI](https://github.com/arnavtaxak/flowforge/actions/workflows/ci.yml/badge.svg)](https://github.com/arnavtaxak/flowforge/actions/workflows/ci.yml) · [MIT license](LICENSE)

Connect a trigger to data transformations, conditions and actions on a visual canvas. Run the graph in a background worker, then inspect each step's input, output, status and duration. The core workflow needs no paid account.

![Smart Notification open in the FlowForge editor with the condition selected](docs/editor.png)

## Try it locally

Install Git, Python 3.12 and Docker Desktop with Linux containers. Start Docker, then run these commands from PowerShell.

```powershell
git clone https://github.com/arnavtaxak/flowforge.git
cd flowforge
python scripts/setup.py
docker compose up -d --build --wait
```

Open [FlowForge](http://127.0.0.1:5173) and create an account. Setup generates local secrets once from .env.example. Keep .env when restarting. Compose runs migrations automatically. Stop with `docker compose down`. See the [deployment guide](docs/DEPLOYMENT.md) for hot reload, migration commands and security limits.

### First workflow in two minutes

1. Choose **New workflow** and give it a name. Click **Manual trigger**, **Transform data** and **Output** in the library.
2. Connect the right handle of each node to the left handle of the next. Select the trigger and set its JSON payload to `{"name":"Ada"}`.
3. Select **Test run**. The default transform maps the input to `{"greeting":"Hello, Ada!"}`. Expand each step or open **History** to see the stored result.
4. Connect Output back to Transform and choose **Validate** to see the cycle error. Select the extra edge and press Backspace to remove it.

**Test run executes the saved draft and can send real messages or incur provider costs.** Activation publishes an independent version. To replace an active graph, deactivate and activate again. Copy new webhook details when you rotate them.

## Examples and features

| Editable template | Path | Requirements |
|---|---|---|
| Data Fetcher | Manual → HTTP GET → Transform → Output | Public internet |
| Smart Notification | Webhook → Condition → Discord or Output | Discord webhook credential and FlowForge webhook secret |
| AI Summary | Manual → AI summarizer → Output | OpenAI API key, model access and billing |

The editor also supports time-zone-aware cron triggers, merges, variable paths, zoom, snapping and a minimap. Accounts have private workflows, revocable sessions, encrypted provider credentials and light or dark appearance. Failed attempts remain visible in execution history.

## How it runs

```mermaid
flowchart LR
    UI[React Flow editor] -->|REST and polling| API[FastAPI]
    API -->|Commit snapshot| DB[(PostgreSQL)]
    API -->|Execution ID| Q[(Redis)]
    S[Scheduler] -->|Claim due slots| DB
    S --> Q
    Q --> W[Celery worker]
    W -->|Claim run and record attempts| DB
    W --> P[HTTP, Discord, OpenAI]
```

- **Browser** uses React, TypeScript, Vite, React Flow, Tailwind CSS, Zustand, TanStack Query, React Router, Zod and Lucide.
- **Server** uses Python, FastAPI, Pydantic, SQLAlchemy, Alembic and PostgreSQL JSONB. A hand-written Kahn traversal orders each directed acyclic graph.
- **Execution** uses Redis to transport jobs and Celery to run them. PostgreSQL keeps the durable history. The browser polls for status.
- **Development** uses Docker Compose and GitHub Actions. Explore the [interactive local API](http://127.0.0.1:8000/docs) or read the [API examples](docs/API.md).

## Run the tests

With the stack running, install Node 24 for the frontend checks. From the repository root on Windows, use the following commands.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend/requirements.txt
.\.venv\Scripts\ruff check backend
Push-Location backend
..\.venv\Scripts\python -m pytest -q
Pop-Location
docker compose exec -T backend alembic check
.\.venv\Scripts\python scripts/smoke.py
Push-Location frontend
npm.cmd ci
npm.cmd run lint
npm.cmd test
npm.cmd run build
npx.cmd playwright install chromium
npm.cmd run e2e
Pop-Location
```

Pytest uses an isolated SQLite database for fast tests and mocks provider calls. CI also provisions PostgreSQL, Redis and the real worker. Playwright creates accounts and executes workflows through the UI. For an optional real HTTP, webhook and scheduler check run `.\.venv\Scripts\python scripts/live_checks.py`. It uses JSONPlaceholder and waits for the next minute boundary. No Discord or AI credentials are used.

## Boundaries and next steps

This is a localhost development stack. Review [security and deployment](docs/DEPLOYMENT.md) before hosting. Keep private content out of workflows and execution logs. Provider secrets belong in Credentials. Branches run sequentially. A failed step stops the run. Cancellation cannot recall an external action. Jobs can be lost around broker or worker failures. The scheduler detects stale runs.

Future work includes a transactional outbox, stronger hosted isolation, parallel independent branches, streaming updates, OAuth integrations and PDF processing.

## Explore the code

[Architecture](docs/ARCHITECTURE.md) · [Learning and interview guide](docs/LEARNING_GUIDE.md) · [Design decisions](docs/DECISIONS.md) · [Plan](docs/IMPLEMENTATION_PLAN.md) · [Progress and verification](docs/PROGRESS.md) · [Contributing](CONTRIBUTING.md)
