# Architecture

React sends JSON to FastAPI through the same origin. PostgreSQL stores users, graphs, versions and runs. The API submits run IDs to Redis. A Celery process reads snapshots and writes results back to PostgreSQL.
