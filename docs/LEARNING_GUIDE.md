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

## Walk through one request

Read [the API examples](API.md) with [the process and database diagrams](ARCHITECTURE.md). For the rest of this guide, browser paths start at frontend/src and Python paths at backend/app.

```mermaid
sequenceDiagram
    participant U as Login form
    participant A as API
    participant D as Database
    U->>A: POST login with email and password
    A->>D: Look up user
    D-->>A: Argon2 hash
    A->>A: Verify password and make random token
    A->>D: Store token digest and expiry
    A-->>U: Return bearer token
    U->>A: PATCH workflow with bearer token
    A->>D: Check digest, expiry, owner and workflow ID
    D-->>A: Owned workflow or missing
    A-->>U: Updated draft or error
```

Open your browser's Network panel during Test run. Find the PATCH followed by a POST returning 202. The first writes a draft. The second makes a snapshot. A 202 means the server accepted work. It says nothing about whether Discord delivered a message. Inspect the GET calls to see which status the worker persisted. Avoid sharing captured requests because they contain your token.

## Work through Kahn's algorithm on paper

```mermaid
flowchart LR
    T[Trigger] --> C[Condition]
    C -->|true| A[Send]
    C -->|false| B[Log]
    A --> M[Merge]
    B --> M
```

Write the initial indegrees next to the nodes. T has zero, C has one, A and B each have one, and M has two. The queue begins with T. Visiting T releases C. Visiting C releases A and B. A reduces the remaining count for M to one. B reduces it to zero. M can now run. Add an edge from M back to C. Removing T leaves no available node, so four nodes remain unprocessed. That is a cycle.

The planner considers both branches. The worker chooses one. If the condition is true, B is skipped. The edge from B to M is inactive. M receives only A. A failed A would instead terminate the run. Change the threshold in [the branching test](../backend/tests/test_processing.py) and predict the new output before running it. A depth-first search could detect cycles too. Kahn's queue exposes when all dependencies have resolved.

## Understand the worker

```mermaid
flowchart TD
    ID[Run ID in Redis] --> Claim{Claim succeeded?}
    Claim -->|No| Stop[Leave existing state alone]
    Claim -->|Yes| Read[Validate snapshot]
    Read --> Next[Select step]
    Next --> Active{Active input or trigger?}
    Active -->|No| Skip[Record skipped]
    Active -->|Yes| Attempt[Record and execute attempt]
    Attempt --> Result{Outcome}
    Result -->|Eligible transient GET| Wait[Wait one or two seconds]
    Wait --> Attempt
    Result -->|Permanent or exhausted| Fail[Fail run]
    Result -->|Success| Save[Store output and activate routes]
    Skip --> More{More nodes?}
    Save --> More
    More -->|Yes| Next
    More -->|No| Done[Finish run]
```

A transaction groups changes so other connections see a complete update. The worker claims with a conditional UPDATE, then releases the transaction before doing slow work. It checks the run again whenever it writes an attempt. Holding a lock during a network request would block cancellation. A GET can often be repeated safely. A timed-out POST may already have delivered a message. Exponential backoff spaces attempts farther apart.

## Follow a credential

```mermaid
flowchart LR
    Input[One-time secret input] --> API[Credentials route]
    Key[Server environment key] --> Encrypt[Fernet encryption]
    API --> Encrypt
    Encrypt --> DB[(Ciphertext)]
    Graph[Credential ID in graph] --> Check[Check owner and provider]
    Check --> DB
    DB --> Decrypt[Worker decrypts]
    Key --> Decrypt
    Decrypt --> Provider[Provider request]
    API --> UI[ID, name and provider only]
```

Encryption is reversible with a key. A password verifier only needs to recognize a match. A Discord connector actually needs the original webhook URL. This explains why credentials use encryption and passwords use a slow hash. The webhook endpoint itself compares digests because it only needs to check the supplied secret.

## Add a node

1. Pick a stable type and create a Pydantic config class in [nodes/config.py](../backend/app/engine/nodes/config.py). Add it to schemas. Decide which fields accept templates.
2. Add a small registered function alongside [the basic nodes](../backend/app/engine/nodes/basic.py). It receives Context and validated config. Return bounded JSON, and use Failure for safe messages. Specify the output shape, timeout, dynamic fields and retry budget. Only use Transient for a genuinely repeatable operation.
3. If you create a module, import it in [executor/run.py](../backend/app/engine/executor/run.py) so registration runs. Use integrations/transport for outbound traffic. Retrieve credentials through the context. Never interpolate a credential into a user-visible field.
4. Add the type to [catalog.ts](../frontend/src/features/editor/catalog.ts) and the relevant field control in Editor.tsx. Keep backend and frontend defaults compatible. Rebuild both the API and worker images.
5. Write tests for good input, bad configuration, missing variables, provider failure and output size. A useful exercise is a node that counts words and returns a JSON count without modifying the input.

## Interview rehearsal

| Prompt | What to explain | Trade-off or follow-up |
|---|---|---|
| Why PostgreSQL plus JSONB? | Ownership, version numbers and attempts are relational. One graph is read as a unit. | A normalized edge table would simplify cross-workflow graph queries. |
| Why two state libraries? | Frequent drag updates stay local. Network data has cache and polling policies. | A single reducer would need explicit cache invalidation. |
| Why validate twice? | Immediate feedback for users, then a fresh check at the worker boundary. | Schema evolution needs version-aware readers. |
| What if Redis restarts? | Run records survive. Lost work eventually fails. | An outbox could make submission recoverable. |
| Can work run in parallel? | Nodes with resolved dependencies are candidates. | Simultaneous writes, cancellation and external side effects require coordination. |
| Does the scheduler guarantee one delivery? | Row locks prevent simultaneous claims on a slot. | External delivery is still uncertain after a crash. |
| Why poll? | An ordinary HTTP client can recover on refresh from the stored job ID. | Polling adds read traffic and delay. Server-sent events could reduce both. |

For a short demo, run Welcome, open a saved result, change the input, then show the previous result. Add a cycle and explain why it fails. Finish by opening Data Fetcher and inspecting the HTTP response before the transform. Talk through the boundaries you actually tested.
