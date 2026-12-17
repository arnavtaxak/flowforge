# Architecture

React sends JSON to FastAPI through the same origin. PostgreSQL stores users, graphs, versions and runs. The API submits run IDs to Redis. A Celery process reads snapshots and writes results back to PostgreSQL.

## Process boundaries

```mermaid
sequenceDiagram
    participant Browser
    participant API
    participant PG as PostgreSQL
    participant Broker as Redis
    participant Worker
    Browser->>API: PATCH draft, then POST execute
    API->>PG: Check ownership and commit snapshot + steps
    API->>Broker: Enqueue execution ID
    API-->>Browser: HTTP 202 and ID
    Broker->>Worker: Deliver task
    Worker->>PG: Claim if QUEUED and read snapshot
    loop In topological order
        Worker->>PG: Record step start
        Worker->>Worker: Resolve input and execute
        Worker->>PG: Record result or error
    end
    Worker->>PG: Commit terminal status
    Browser->>API: Poll run and steps
    API->>PG: Filter by owner through workflow
    API-->>Browser: Return persisted values
```

The visual editor uses React Flow for coordinates and gestures, Zustand for mutable draft state, and TanStack Query for remote state and polling. The serializer deliberately excludes layout measurements and selection. A saved graph may be incomplete. Validate, Publish, Activate and Test run check the execution contract. Test run saves the current draft first and can have real side effects. Active triggers keep using the version captured at activation.

## Data model

```mermaid
erDiagram
    USERS ||--o{ SESSIONS : has
    USERS ||--o{ CREDENTIALS : owns
    USERS ||--o{ WORKFLOWS : owns
    WORKFLOWS ||--o{ VERSIONS : publishes
    WORKFLOWS ||--o{ EXECUTIONS : records
    VERSIONS o|--o{ EXECUTIONS : supplies
    EXECUTIONS ||--o{ NODE_EXECUTIONS : tracks
    WORKFLOWS ||--o{ WEBHOOKS : enables
    WORKFLOWS ||--o{ SCHEDULES : enables
```

- The unique email identifies a user. Sessions store a digest and expiry. Ownership flows from users to workflows and then to child resources. Credentials have their own owner. Changing the ID in a graph does not grant permission to read a credential.
- A workflow stores an editable JSONB draft. A row lock serializes version allocation. A unique pair of workflow ID and version number prevents duplicates. The optional active version FK points back to a version in that workflow. Activation writes a version and switches trigger bindings in one transaction. Deactivation clears the pointer. No endpoint edits a published version.
- Each execution copies its graph and trigger data. A draft run has no version ID. Node attempts use a unique triple of run ID, node ID and attempt number. Inputs and outputs are JSONB. Timestamps support duration calculations. Deleting a workflow cascades through its history, triggers, schedules and versions. The credential reference inside a node is a JSON ID, so deleting a credential can break future runs.
- The application enforces snapshot immutability. A database administrator can change stored records. Snapshotting the graph does not freeze external service data, credential values or future implementation changes.

## Planner and executor

Read [the graph planner](../backend/app/engine/graph/plan.py) alongside [the executor](../backend/app/engine/executor/run.py). Dictionaries index nodes, incoming edges, outgoing edges and indegrees. Kahn's queue retains definition order for ties. A reachability set grows only from the single trigger. Time and space are both O(V + E) for the graph traversal, with configuration validation and JSON processing counted separately.

An edge is active after its source succeeds and its optional port matches. A skipped source activates nothing. Once all parents have been visited, a node with no active input is skipped unless it is the trigger. One active input passes its value directly. Multiple active inputs form an object keyed by source ID. Merge always preserves the keys, even for one active input. A node failure stops the whole run and skips outstanding steps. The worker reconstructs active edges in memory. Reloading the browser reads persisted attempts.

## Delivery and failure modes

The API commits before sending the task. Redis carries an ID. PostgreSQL retains the job. A conditional update protects against duplicate claims. Celery uses early acknowledgment. Broker loss or a crash between commit and enqueue can leave work queued. The scheduler marks stale queued or running jobs failed after RUN_TIMEOUT plus 60 seconds, checking about every 30 seconds. There is no transactional outbox, automatic replay of lost work or exactly-once guarantee. Failed submission returns 503 and attempts to mark the queued job failed.

The worker records each attempt separately. Eligible transient GET failures include timeout, protocol interruption and 429, 502, 503 or 504. Up to three attempts wait one and then two seconds. Other HTTP statuses remain inspectable. The HTTP node returns redirects without following them. Side effects use one attempt. Cancellation stops future work at persistence boundaries. If a request is already in flight, check the provider before manually retrying.

The scheduler locks a due row with SKIP LOCKED, calculates its next occurrence from the current time and commits the new slot alongside the run. No backlog replay. Redis is outside that transaction. Clock changes and local daylight-saving transitions deserve explicit tests for each deployment.
