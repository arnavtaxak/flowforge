# Running FlowForge

## Local development

Install Python 3.12 and Docker Desktop with Linux containers. Run the following from the repository root in PowerShell or a POSIX shell.

```powershell
python scripts/setup.py
docker compose up -d --build --wait
docker compose ps
docker compose exec -T backend alembic check
```

Setup reads [.env.example](../.env.example), generates a URL-safe database password and a Fernet key, and opens .env in exclusive creation mode. If you already have .env, keep it. The database volume remembers its original password. A new Fernet key cannot decrypt old credentials.

Open [the UI](http://127.0.0.1:5173) or [API docs](http://127.0.0.1:8000/docs). Only loopback ports 5173 and 8000 are published. PostgreSQL and Redis use Compose DNS on the private default network. The backend runs Alembic before accepting traffic. Workers and the scheduler wait for readiness. Check service health with `docker compose ps`. After changing source files or configuration, repeat the up command to rebuild affected images.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/ready
docker compose logs --tail 40 worker scheduler
docker compose exec backend alembic current
docker compose exec backend alembic upgrade head
docker compose down
```

Down preserves the database volume. Avoid the volume removal flag unless intentionally erasing all accounts and history. If a port is occupied, stop the conflicting service or update the host mapping and local test URLs.

## Development loop

To use Vite hot reload, stop only the frontend container with `docker compose stop frontend`. Run `npm ci` and `npm run dev -- --host 127.0.0.1` in frontend with Node 24. Vite proxies /api to the local backend. Run Python unit tests against an isolated SQLite database as described in the README. Compose is the reference environment for JSONB, row locks, migrations and Celery.

For a schema change update the models and rebuild the API image without running a new migration. Against a disposable development database with the previous revision applied, generate a revision using PowerShell.

```powershell
docker compose build backend
docker compose run --rm -v "${PWD}/backend:/app" backend alembic revision --autogenerate -m "describe the change"
```

Review constraints, data transformations and downgrade operations before upgrading. Test on a backup first. The initial migration explicitly creates the circular foreign key after both tables exist.

## Configuration

| Variable | Meaning |
|---|---|
| POSTGRES_PASSWORD | Generated local password. Use URL-safe characters. |
| FERNET_KEY | Generated 32-byte key encoded as URL-safe base64. Back up separately. |
| RUN_TIMEOUT | Worker soft limit in seconds, default 120. Hard limit adds ten seconds. |
| NODE_TIMEOUT | Default upper bound of 15 seconds, also capped by each node policy. |
| MAX_NODES | Default 100. Schema caps drafts at 500 nodes and 2,000 edges. |
| RETENTION_DAYS | Finished run retention, default 14, minimum one day. |
| OPENAI_MODEL | Model available to the supplied account. Default gpt-4.1-mini. |
| DATABASE_URL, REDIS_URL, API_TARGET | Set inside Compose for service-to-service routing. |

## Before hosting outside localhost

This Compose stack is a development environment. For a shared deployment, serve frontend/dist as static files behind HTTPS with SPA fallback and proxy /api to FastAPI. Use the same origin, strict browser security headers, and a restrictive content security policy. Strip webhook paths, authorization headers and request bodies from proxy logs. Keep database and Redis inaccessible from the internet. Run the worker on an isolated network with outbound filtering and block metadata services at the firewall. Configure database backups, restore drills, queue depth alarms and credential key rotation. Apply migrations once before rolling out compatible API and worker images. Keep a single scheduler until operational failover has been tested.

## Security boundaries

- The API accepts JSON up to 256 KiB. Workflow values are limited to 128 KiB when encoded. Inputs, outputs, drafts and snapshots are ordinary database JSON. The vault encrypts provider values only. Common sensitive keys are rejected in drafts or redacted in logs. Arbitrary strings, URLs, query parameters, field names and provider output can still carry sensitive information. Keep secrets and personal data out of them.
- Sessions expire after 12 hours. Browser tab storage is accessible to JavaScript. XSS could steal a session. No cross-origin API access is enabled by default. Add email verification, recovery, stronger abuse protections and a shared rate limiter before open registration. Current limits are per process and peer per minute, with 30 auth attempts, 120 writes and 900 reads. Proxy clients may share a bucket.
- Webhooks authenticate possession of two random values. They lack timestamp signatures and replay deduplication. Use trusted senders and rotate by deactivating and reactivating. Anyone with the values can trigger the active graph, including billable actions.
- HTTP requests use public IPv4 destinations on standard ports, verify TLS hostnames for HTTPS and never follow redirects. Plain HTTP lacks transport privacy. DNS and socket timeouts are supplemented by a process deadline. Use an outbound allowlist for untrusted users. Restrict public egress independently of application checks.
- Run cleanup depends on scheduler availability. Drafts, users and versions remain until deleted. Backups may outlive retention. Deleting a workflow cascades to history. Cancellation cannot undo in-flight network actions.
- The local tests create disposable accounts. Use a separate deployment for demos with sensitive data. Never run the browser suite against production.
