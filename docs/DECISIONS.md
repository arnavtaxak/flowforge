# Design decisions

- One Python application serves two processes. This keeps validation consistent and lets slow integrations run outside the API process.
- JSONB preserves a complete graph in one transaction. Relational rows make owner checks and execution history easy to query.
- Use bearer sessions and a same-origin proxy. A server-side session row supports immediate revocation.

## 1 · Foundation

Add the active-version foreign key after both tables exist. Keep PostgreSQL and Redis internal to Compose.

## 2 · Accounts and workflows

Use Argon2id for slow password checks. Random, high entropy session tokens need only a SHA-256 lookup digest. Session storage limits sign-in to this tab.

## 3 · Visual editor

Persist domain fields only. Preserve node IDs across layout and label changes.

## 4 · Graph validation

Save incomplete drafts, validate on publish and again at execution. Serialize version numbering under a row lock.

## 5 · Data flow

Use synchronous node functions in Celery processes and resolve only declared dynamic fields. Credentials and trigger payloads stay literal.

## 6 · Background runs

Commit the snapshot and pending steps before enqueue. A conditional database update claims one queued ID. Cancellation is cooperative.

## 7 · Branches and network calls

Pin the checked IP and preserve TLS hostname verification. Never follow redirects. Retry transient reads only. A failed node aborts the run.

## 8 · Protected integrations

Fernet protects credential values. Keep identifiers in graphs. The webhook requires a second random value in a header and activation rotates both values.

## 9 · Scheduling and templates

Use PostgreSQL row locks with SKIP LOCKED in one small scheduler process. Schedule in the requested local time and store UTC instants.

## 10 · Security and browser verification

Use a bounded request reader ahead of parsing. Local per-process rate buckets are simple but require a shared gateway when adding replicas. CI creates fresh disposable configuration.

## Final verification

Load the visual editor on demand so the sign-in route avoids the graph library bundle. Drafts must use renderable node types and unique IDs even before execution validation. Keep real public-network and clock-dependent checks in scripts/live_checks.py. CI uses the local worker and deterministic fixtures so a provider outage cannot fail the core build.
