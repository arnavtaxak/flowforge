# Delivery plan

Each row is a checkpoint. Run the checks before moving on, review the diff, then commit and push. Use feature branches and fast-forward main after tests. Document partial verification separately.

| Phase | Build | Gate |
|---|---|---|
|0|Inspect repository and tools, agree scope|Check links, ignored secrets and remote|
|1|Vite, FastAPI, Compose, PostgreSQL schema, Redis|Build, migrations and readiness|
|2|Accounts, private workflow CRUD and dashboard|Login, expiry and cross-account integration tests|
|3|React Flow graph editor and settings|Edit and serialize a connected graph|
|4|Validate and publish graphs|Kahn ordering, cycles, reachability and schema tests|
|5|Node registry, resolver and sequential engine|Pass real input to transform and output|
|6|Celery, execution records and polling|Verify snapshots, duplicate claims and history|
|7|HTTP, branching and joins|Check both paths, skip propagation and blocked destinations|
|8|Encrypted credentials, Discord, AI and webhook|Verify ownership, redaction and webhook authentication|
|9|Cron and reusable templates|Check duplicate prevention and copies|
|10|Security, UI, CI and documentation|Run browser journeys and full suite against Compose|

Defer OAuth, PDF extraction, parallel branches and streaming until the sequential model is dependable.
