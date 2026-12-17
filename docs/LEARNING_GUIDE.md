# Study path

Start with a manual trigger, transform and output. Trace a value from the editor to the API, database, worker and back. Try predicting what happens if you edit the graph while the job waits.

## 1 · Foundation

A migration is a versioned schema change. Compare backend/app/models/entities.py with migrations/versions. Alembic orders tables before foreign keys. A health check asks whether Python responds. Readiness also checks the database and broker. Why would a healthy process be unready?

## 2 · Accounts and workflows

Trace frontend/src/features/auth/Login through services/api to backend/app/api/routes/accounts. A JWT could avoid a lookup but complicates logout. core/auth.owned filters by owner and ID together. Why is an unguessable UUID alone insufficient?

## 3 · Visual editor

Drag a block in features/editor/Editor.tsx. React Flow sends changes to stores/editor.ts. Zustand owns the in-memory draft. TanStack Query handles saved data. Why strip selection and measured widths from a snapshot?

## 4 · Graph validation

In graph/plan.py count unmet inputs. Queue every zero, remove one node, decrement each successor and enqueue new zeros. An empty queue with vertices left means a cycle. Each vertex enters once and each edge is visited once, O(V + E). Why separately track reachable IDs when disconnected sources can also enter the queue?

## 5 · Data flow

Read Context.lookup in engine/context/values.py. It walks JSON keys and list indexes only. A standalone token can carry an object. Surrounding text requires scalar values. In executor/run.py, a registry replaces a growing switch statement. Why should an input containing braces never be evaluated a second time?

## 6 · Background runs

Read services/jobs.py and workers/tasks.py. Two workers may see one ID, but only one UPDATE can change QUEUED to RUNNING. A transaction commits before each network call. features/executions/Runs polls persisted state. Why can a worker crash after a message is sent but before recording success?

## 7 · Branches and network calls

Trace test_branches in tests/test_processing.py. Topological order settles all parents before a merge. An inactive incoming edge contributes nothing. Zero active inputs skips a non-trigger. A merge returns a map keyed by active source IDs. Why would fetching a hostname again after checking DNS create a race?

## 8 · Protected integrations

Follow the picker in Editor.tsx to services/vault.py. The API encrypts a secret once. A worker scopes its lookup to the owner and provider before decryption. Hashing a webhook secret supports verification but cannot recover a Discord URL. Why must the encryption key be backed up separately?

## 9 · Scheduling and templates

In workers/scheduler.py find tick. One transaction advances the next occurrence and inserts a job. A concurrent scanner skips the locked row. A second scan sees a future time. Compare catch-up versus coalescing after downtime. Why could a repeated local clock time matter?

## 10 · Security and browser verification

Compare tests/test_jobs.py with frontend/e2e/workflow.spec.ts. The first controls task delivery and checks duplicate claims. Playwright uses the real API, broker and worker. What failures can only the full-stack test catch?
