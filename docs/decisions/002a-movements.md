# Slice 2a decisions and lessons

**Spec:** `specs/002a-movements.md` | **Log:** `docs/log/002a-movements.md` | **Written:** 2026-12-31

Same format as `docs/decisions/000-setup.md`, which explains the fields. The spec's own
decision table (D1 to D13) records what was decided. This file adds the reasons and
alternatives for the ones worth reusing.

## Summary
| ID | Decision | Source | Importance |
|---|---|---|---|
| [A10](#a10) | Calculate the current balance, never store it | Claude | High |
| [A11](#a11) | Check and save with the data reserved | Claude | Medium |
| [A12](#a12) | Positive amounts plus a direction | Claude | Medium |
| [A13](#a13) | The page is chosen from the end of the address | Claude | Medium |
| [F9](#f9) | Money out and Money in as two columns | Claude | Medium |
| [P1](#p1) | Two pull requests for one slice | Claude, approved by the owner | High |
| [T11](#t11) | Break each protection to prove its test works | Claude (build) | High |
| [T12](#t12) | Look at the page with the longest values | Claude (build) | High |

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

### A13
**The page is chosen from the end of the address**
- **What:** `#/accounts/3` shows account 3. A few lines in `App.tsx` read it.
- **Why:** Back, reload and bookmarks work, without a new package or any change in the backend.
- **Alternatives:** a router package, which does much more than two pages need; keeping the open account only in memory, which breaks Back and reload.
- **Trade-off:** with many kinds of pages, a router would become the simpler choice.
- **AI SDLC importance: Medium.** Agents tend to add a package by habit. The rule to ask first makes the small solution visible.

## Functional decisions

### F9
**Money out and Money in as two columns**
- **What:** each amount appears in the column for its direction, without a sign or colour.
- **Why:** in this app, a minus sign and red mean money owed. Using them for spending too would give them two meanings.
- **Alternatives:** one column with signs; one column with arrows or words.
- **AI SDLC importance: Medium.** The spec didn't say how to show the direction. An older rule of the owner decided it, and the agent said so before building.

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
- **What:** in a copy of the code, 12 lines were broken one at a time, such as the check of the opening date. A test failed each time. The same was done with 9 lines of the page.
- **Why:** a passing test doesn't show that it would notice the mistake.
- **Alternatives:** trust that the tests failed before the code existed.
- **AI SDLC importance: High.** When an agent writes both the code and its tests, this checks the tests.

### T12
**Look at the page with the longest values**
- **What:** pictures in a normal and a narrow window, with the longest payee, note and amount.
- **Why:** they showed a cut-off hint and a table wider than it needed to be. All the tests passed.
- **Alternatives:** trust the tests, which don't see the layout.
- **AI SDLC importance: High.** An agent can look at pictures too. Ask it to.

## New reusable rules
1. Don't store what can be calculated, until it is measured to be too slow. ([A10](#a10))
2. If a check depends on saved data, ask what could change before the save. ([A11](#a11))
3. Split a slice by what the reviewer must understand, not by size alone. ([P1](#p1))
