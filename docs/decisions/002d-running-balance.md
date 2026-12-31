# Slice 2d decisions and lessons

**Spec:** `specs/002d-running-balance.md` | **Log:** `docs/log/002d-running-balance.md` | **Written:** 2026-12-31

Same format as `docs/decisions/000-setup.md`, which explains the fields.

## Summary
| ID | Decision | Source | Importance |
|---|---|---|---|
| [F11](#f11) | Upcoming movements show the expected balance | Owner | Medium |
| [T13](#t13) | One rule for plus or minus, and a check that ties both balances | Claude (build) | High |

## Functional decisions

### F11
**Upcoming movements show the expected balance**
- **What:** in Upcoming, the column continues from the current balance. The current balance itself doesn't change.
- **Why:** it answers "how much will be left after that payment?" without mixing expected money with real money.
- **Alternatives:** the column only in Movements; the column in both, but empty in Upcoming.
- **AI SDLC importance: Medium.** The request said "a third column" and didn't mention upcoming movements. One question avoided a guess.

## Testability and maintainability decisions

### T13
**One rule for plus or minus, and a check that ties both balances**
- **What:** the current balance and the column use the same small function. In every example, the test also checks that the newest row equals the current balance.
- **Why:** two calculations of the same number can drift apart after a later change.
- **Alternatives:** take the current balance from the last row, which would tie the account list to a calculation it doesn't need; test each one on its own.
- **AI SDLC importance: High.** Agents often write a second version of a rule next to the first. Ask for one rule, and a test that compares the results.
