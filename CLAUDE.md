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
- The owner is learning TypeScript and React. Prefer simple function components, and explain every pattern and component requirement is removed from this guide.
- No login, cloud or multi-user code. The online version is a future release with its own spec.

## Commands
<!-- Fill in once the slice 0 plan is approved: install, run, test, lint, generate client -->

## Domain rules
- Money is stored as integer cents. Never use float for money.
- Never add ARS and USD together.
- Savings account: positive balance means money available.
- Credit card account: positive balance means money owed. Purchases increase it; payments reduce it.
- A purchase counts as spending on its purchase date. An installment purchase counts month by month, one installment at a time. Paying the card is a transfer, never spending.
- Transfers and card payments never convert currency. Both accounts must use the same one.
- Keep calculations separate from interface and storage code, so they can be tested alone.

## Never
- Put real financial data in code, tests, specs, logs or prompts. Use synthetic data.
- Open or read files in `data/`. Real data lives there, and it is excluded from git.
- Store account numbers, card numbers, passwords or tokens.
- Accept connections from other devices. Listen on 127.0.0.1 only.
- Weaken, skip or delete a test to make the build pass.
- Build anything outside the current spec.
