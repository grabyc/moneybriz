# Slice 2a decisions and lessons

**Spec:** `specs/002a-movements.md` | **Log:** `docs/log/002a-movements.md` | **Written:** 2026-12-31

Same format as `docs/decisions/000-setup.md`, which explains the fields. The spec's own
decision table (D1 to D13) records what was decided. This file adds the reasons and
alternatives for the ones worth reusing. It covers the backend; the page will add its own.

## Summary
| ID | Decision | Source | Importance |
|---|---|---|---|
| [A10](#a10) | Calculate the current balance, never store it | Claude | High |
| [A11](#a11) | Check and save with the data reserved | Claude | Medium |
| [A12](#a12) | Positive amounts plus a direction | Claude | Medium |
| [P1](#p1) | Two pull requests for one slice | Claude, approved by the owner | High |
| [T11](#t11) | Break each protection to prove its test works | Claude (build) | High |

## Architectural decisions

### A10
**Calculate the current balance, never store it**
- **What:** each time, the balance is the opening balance plus the movements dated up to today.
- **Why:** a stored balance can disagree with its movements after an edit or a crash. Upcoming movements also start counting by themselves.
- **Alternatives:** store the balance and update it with each movement.
- **Trade-off:** every movement is read to show the list. With 20.000 made-up movements this took 0,3 seconds. Slice 3 will import many, so its spec should set a speed goal.
- **AI SDLC importance: High.** There is one short function to review, instead of every place that could forget to update a balance.

### A11
**Check and save with the data reserved**
- **What:** for checks that depend on other saved data, the storage code reserves the database, calls the rule, and saves.
- **Why:** another tab could add a movement between "this account has none" and "change its currency".
- **Alternatives:** check first and accept the small risk, as a household rarely saves twice at once; repeat the rule inside the database code.
- **Trade-off:** passing a function to another function is harder to read the first time. The backend guide explains it.
- **AI SDLC importance: Medium.** Agents often write "check, then save". Ask what happens between the two.

### A12
**Positive amounts plus a direction**
- **What:** a movement stores money out or money in, and an amount above zero.
- **Why:** it is what the person chose and typed. One function decides what it means for each account type.
- **Alternatives:** a signed amount, whose meaning would be the opposite on a card.
- **AI SDLC importance: Medium.** Sign mistakes look plausible, so the fewer places decide a sign, the better.

## Process decisions

### P1
**Two pull requests for one slice**
- **What:** the backend first, without changing what the page does, then the page.
- **Why:** the money rules get their own review, in the language the owner knows best.
- **Alternatives:** one large pull request; two smaller specs.
- **Trade-off:** between the two, `main` holds requests that no page uses. The acceptance checks are ticked in the second.
- **AI SDLC importance: High.** An agent writes faster than a person can review, so the size of the review sets the pace.

## Testability and maintainability decisions

### T11
**Break each protection to prove its test works**
- **What:** in a copy of the code, 12 lines were broken one at a time, such as the check of the opening date. A test failed each time.
- **Why:** a passing test doesn't show that it would notice the mistake.
- **Alternatives:** trust that the tests failed before the code existed.
- **AI SDLC importance: High.** When an agent writes both the code and its tests, this checks the tests.

## New reusable rules
1. Don't store what can be calculated, until it is measured to be too slow. ([A10](#a10))
2. If a check depends on saved data, ask what could change before the save. ([A11](#a11))
3. Split a slice by what the reviewer must understand, not by size alone. ([P1](#p1))
