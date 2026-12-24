# Spec 000: Project setup

## Goal
A test page shows text it gets from the API, with CI running.

## Non-goals
Accounts, database tables, styling beyond the default.

## Constraints
- backend/ uses uv; frontend/ uses npm. Commit both lock files.
- FastAPI serves the built frontend on 127.0.0.1 only.
- The frontend calls the API through the generated client.

## Acceptance checks
- [ ] AC1: One documented command starts the app.
- [ ] AC2: The page shows text returned by the API.
- [ ] AC3: CI runs ruff, pytest, Vitest, the frontend build, one Playwright test and a secret scan on every pull request.
- [ ] AC4: A failing test blocks the merge.
- [ ] AC5: CI fails if the generated client is out of date.
- [ ] AC6: The Commands section of CLAUDE.md is filled in.