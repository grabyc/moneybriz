# Slice 1 decisions and lessons

**Specs:** `specs/000a-local-safety.md`, `specs/001-accounts.md` | **Log:** `docs/log/001-accounts.md` | **Written:** 2026-12-26

Same format as `docs/decisions/000-setup.md`, which explains the fields. The spec's own
decision table (D1 to D18) records what was decided. This file adds the reasons and
alternatives for the ones worth reusing.

## Summary
| ID | Decision | Source | Importance |
|---|---|---|---|
| [F4](#f4) | Interview the owner before planning | Owner | High |
| [F5](#f5) | The opening balance is from the end of the day | Owner | High |
| [F6](#f6) | One number format for typing and showing | Owner | High |
| [D4](#d4) | Debt is shown with a minus sign and in red | Owner | Medium |
| [D5](#d5) | Help text changes with the account type | Claude | Medium |
| [D6](#d6) | Nothing is preselected | Claude | Medium |
| [D7](#d7) | Type dates day first, with the app's own calendar | Owner | Medium |
| [A6](#a6) | Money, rules and storage are separate files | Claude | High |
| [A7](#a7) | The backend sends amounts ready to display | Claude | High |
| [S6](#s6) | Safety gets its own spec first | Owner | High |
| [S7](#s7) | Unique nicknames are enforced twice | Claude | Medium |
| [T6](#t6) | Tests can never reach the real data folder | Claude | High |
| [T7](#t7) | Fail against stubs, not missing files | Claude (build) | High |
| [T8](#t8) | Look at the real page | Claude (build) | High |

## Functional decisions

### F4
**Interview the owner before planning**
- **What:** short rounds of questions, each with options, a recommendation and the consequences.
- **Why:** the spec looked complete, but had gaps only the owner could fill.
- **Alternatives:** list assumptions in the plan; workshop with the whole household.
- **AI SDLC importance: High.** Questions are cheap before the code and expensive after it. Reading the brief again after the interview found two more.

### F5
**The opening balance is from the end of the day**
- **What:** movements count from the day after the opening date.
- **Why:** it matches the closing balance on a bank statement.
- **Alternatives:** start of the day; store an exact time.
- **AI SDLC importance: High.** Two later slices could each assume something different, and the balance would be wrong by one day's movements.

### F6
**One number format for typing and showing**
- **What:** a dot always means thousands and a comma always means decimals. `0.500` is rejected.
- **Why:** people type amounts the way the app shows them.
- **Alternatives:** accept both separators and reject unclear cases (the original spec); format the text while typing.
- **AI SDLC importance: High.** For money, an amount that is misread is worse than one that is rejected. Ask for examples that look valid but are not.

## Design and UX/UI decisions

### D4
**Debt is shown with a minus sign and in red** (changed 2026-12-28)
- **What:** card debt and overdrawn savings show a minus sign and are red. Screen readers also announce the meaning.
- **Why:** the first version used only colour, for the look of accounting tools. The owner changed it so that black-and-white prints stay clear.
- **Alternatives:** colour only (the first version); visible words; parentheses.
- **Trade-off:** a card debt is typed as `80.000` and shown as `-80.000,00`. Asking for the minus in the form would match, but forgetting it would record a debt as money in favor.
- **AI SDLC importance: Medium.** The agent explained the drawback once and followed the owner's decision. Using the result changed that decision, and one function and its tests were enough to change it.

### D5
**Help text changes with the account type**
- **What:** a card asks for "Amount you owe, without installments still to come".
- **Why:** the same number means opposite things for a card and a savings account.
- **Alternatives:** one general text; two separate forms; a confirmation step.
- **AI SDLC importance: Medium.** Prevents a mistake the backend cannot detect, because both signs are valid.

### D6
**Nothing is preselected**
- **What:** type and currency start empty. Only the date has a default.
- **Why:** a wrong default is easy to miss, and accounts cannot be edited yet.
- **Alternatives:** preselect the most common choice.
- **AI SDLC importance: Medium.** Agents tend to add defaults for convenience. Ask what happens when the default is wrong.

### D7
**Type dates day first, with the app's own calendar** (changed 2026-12-28)
- **What:** a text field in `DD/MM/YYYY` plus a calendar button. The computer's settings no longer matter.
- **Why:** the first version used the browser's date picker, which could show `12/01/2026` while the list showed `01/12/2026`.
- **Alternatives:** the browser's picker (the first version); a calendar without typing; building a calendar.
- **Trade-off:** one more dependency, `react-day-picker`, which also installs `date-fns` and `@date-fns/tz`.
- **AI SDLC importance: Medium.** The tests in a simulated browser passed while keyboard users landed on the wrong button. Only the test in a real browser caught it.

## Architectural decisions

### A6
**Money, rules and storage are separate files**
- **What:** `money.py` converts amounts, `accounts.py` holds the rules, `storage.py` holds the database.
- **Why:** money rules can be tested without a server or a database.
- **Alternatives:** validation inside the database model or the API model.
- **AI SDLC importance: High.** Small files with one job are easier to review, and give an agent less to break.

### A7
**The backend sends amounts ready to display**
- **What:** the API returns `-80.000,00` and whether it is debt. The page never sees cents.
- **Why:** the sign rule exists once, in tested Python.
- **Alternatives:** send cents and format in the browser.
- **AI SDLC importance: High.** Keeps financial meaning out of the code the owner finds hardest to review.
- **Lesson:** at first the colour depended on the word "owed". Never derive logic from display text.

## Security decisions

### S6
**Safety gets its own spec first**
- **What:** the host name check and the `data/` rule were merged before any data file existed.
- **Why:** protection added later leaves a period without it.
- **Alternatives:** include it in the accounts slice; wait until real data.
- **AI SDLC importance: High.** The rule later stopped one of the agent's own commands. It was tested in real sessions, which also showed that a script can still get through.

### S7
**Unique nicknames are enforced twice**
- **What:** the rules give a clear message, and the database refuses duplicates.
- **Why:** two submissions at the same moment can both pass the first check.
- **Alternatives:** only disable the button; only check in code.
- **AI SDLC importance: Medium.** Agents often check first and save later. Ask what happens between the two.

## Testability and maintainability decisions

### T6
**Tests can never reach the real data folder**
- **What:** every backend test gets a temporary folder automatically, and the end-to-end test starts the app with another one.
- **Why:** the end-to-end test runs the real start command, so it would have written to real data.
- **Alternatives:** remember to set the folder in each test; delete test data afterwards.
- **AI SDLC importance: High.** Make the safe behaviour automatic. Agents and people both forget.

### T7
**Fail against stubs, not missing files**
- **What:** empty functions were added first, so each test failed on its own check.
- **Why:** when an import is missing, every test fails and none tells you anything.
- **Alternatives:** accept import errors as the failing step, as in slice 0.
- **AI SDLC importance: High.** It revealed a test that passed without the feature.

### T8
**Look at the real page**
- **What:** screenshots with synthetic accounts, in a normal and a narrow window.
- **Why:** they showed two problems that 106 passing tests had not.
- **Alternatives:** automated screenshot comparison; manual testing by the owner only.
- **AI SDLC importance: High.** Tests check what someone thought of. Looking finds the rest.

## New reusable rules
1. After an interview, compare the answers with each other, then with the brief. ([F4](#f4))
2. For any balance or total, define the exact moment it describes. ([F5](#f5))
3. List inputs that look valid but could be misread, and decide each one. ([F6](#f6))
4. State a drawback once, clearly, then follow the owner's decision and record the trade-off. ([D4](#d4), [D7](#d7))
5. Never derive logic from display text. ([A7](#a7))
6. Make tests unable to reach real data, not just unlikely to. ([T6](#t6))
7. Check which new tests pass before the code exists. ([T7](#t7))
8. Take screenshots of every changed screen, including a narrow one. ([T8](#t8))
