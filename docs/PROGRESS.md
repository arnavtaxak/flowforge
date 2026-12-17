# Verification log

## 0 · Repository and plan

Cloned public main at 0316cb4. Only README.md existed. No AGENTS.md. Git 2.55, Python 3.12, Node 24 and Docker Compose 5 available. Git Credential Manager lists the owner. GitHub CLI absent. Added the plan, architecture, API, study guide, decisions, license and Git exclusions. Check with git diff --check and git check-ignore .env. No runtime yet.

## 1 · Foundation

After 85e6319, added backend models, baseline migration, health routes, frontend build, scripts/setup.py and Compose. npm run build passed, one pytest passed, all four services healthy with docker compose up --build -d --wait and alembic check found no drift. Frontend is a shell.

## 2 · Accounts and workflows

After 3caa1ce, added core/auth, schemas, accounts and workflows routers, auth and Home components, API client and tests. python -m pytest passed 3 tests including expiry and isolation. npm run lint, test (1) and build passed. Draft editing follows.
