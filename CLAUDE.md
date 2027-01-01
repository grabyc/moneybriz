# MoneyBriz

Local app for one household to record spending and see balances per currency. It handles personal financial data.

## Workflow
1. Work on one spec from `specs/` at a time. The spec is the source of truth.
2. Propose a plan and wait for approval before changing any file.
3. Write tests from the spec's examples first, and show them failing.
4. Implement the smallest change that passes them.
5. Finish by showing the real test and lint output, and which test covers each acceptance check.

If a spec is unclear, contradictory or missing a case, stop and ask. Don't guess, and don't edit a spec without approval.

## Stack
- `backend/`: Python, FastAPI, SQLModel, SQLite, pytest, ruff
- `frontend/`: React, TypeScript (strict mode), Vite, Tailwind, shadcn/ui, Vitest
- End-to-end tests: Playwright
- Ask before adding any dependency not listed here, and say why it's needed

## Architecture rules
- All validation and money calculations live in the backend. The frontend displays results and sends amounts as the text the user typed.
- The frontend calls the API only through the client generated from the OpenAPI schema. Never edit generated code by hand.
- FastAPI serves the built frontend, so the household runs one app at one local address.
- The owner is learning TypeScript and React. Prefer simple function components, and explain every pattern and component until this line is removed from this guide.
- Each file has one job. If a change gives a file a second one, split it in the plan.
- Rules and calculations receive what they need (data, today's date, a check) and never import web or database code, so they can be tested alone.
- Share code at the third repetition, not before. Add a class, interface or layer only when the current spec needs it.
- If a change alters the structure, data model or stack, update `docs/architecture/` in the same PR.
- This is a desktop version: design and check pages for a browser window on a computer. A mobile phone version will be considered in the future; don't build for it now.
- No login, cloud or multi-user code. The online version is a future release with its own spec.

## Commands
Run from the repo root, with Node from `.nvmrc` (`nvm use`) and uv installed.

- Run the app: `./start.sh`, then open http://127.0.0.1:8000. It also installs and builds what it needs.
- Go back to a backup: stop the app, then `./restore.sh`. For the owner to run: it uses the real data. Test it only with `MONEYBRIZ_DATA_DIR` set to a temporary folder.
- Install for development: `(cd backend && uv sync --locked)` and `(cd frontend && npm ci && npx playwright install chromium)`
- Backend tests: `(cd backend && uv run pytest)`
- Frontend tests: `(cd frontend && npm test)`
- End-to-end test: `(cd frontend && npm run e2e)`. It starts the app itself, so stop any running copy first.
- Lint: `(cd backend && uv run ruff check && uv run ruff format --check)`
- Type check and build: `(cd frontend && npm run build)`
- Generate client, after any API change: `scripts/generate-client.sh`
- Check the committed client is up to date: `scripts/check-client.sh`

## Domain rules
- Money is stored as integer cents. Never use float for money.
- Never add ARS and USD together.
- Savings account: positive balance means money available.
- Credit card account: positive balance means money owed. Purchases increase it; payments reduce it.
- When displayed, money owed always has a minus sign and is red: card debt and overdrawn savings. This is display only; stored and typed amounts keep the signs above.
- A purchase counts as spending on its purchase date. An installment purchase counts month by month, one installment at a time. Paying the card is a transfer, never spending.
- Transfers and card payments never convert currency. Both accounts must use the same one.

## Never
- Put real financial data in code, tests, specs, logs or prompts. Use synthetic data.
- Open or read files in `data/`. Real data lives there, and it is excluded from git.
- Store account numbers, card numbers, passwords or tokens.
- Accept connections from other devices. Listen on 127.0.0.1 only.
- Weaken, skip or delete a test to make the build pass.
- Build anything outside the current spec.
