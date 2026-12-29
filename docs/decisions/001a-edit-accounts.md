# Slice 1a decisions and lessons

**Spec:** `specs/001a-edit-accounts.md` | **Log:** `docs/log/001a-edit-accounts.md` | **Written:** 2026-12-29

Same format as `docs/decisions/000-setup.md`, which explains the fields. The spec's own
decision table (D1 to D8) records what was decided. This file adds the reasons and
alternatives for the ones worth reusing.

## Summary
| ID | Decision | Source | Importance |
|---|---|---|---|
| [F7](#f7) | Everything can be edited until there are movements | Owner | High |
| [D8](#d8) | A notice when the type changes | Owner | High |
| [D9](#d9) | Deleting is out of the way, and Cancel has the focus | Owner, Claude | Medium |
| [A8](#a8) | One form and one set of rules for adding and editing | Claude | High |
| [S8](#s8) | A deleted account's number is never reused | Claude | High |
| [T9](#t9) | Focus is tested in a real browser | Claude (build) | High |

## Functional decisions

### F7
**Everything can be edited until there are movements**
- **What:** all five fields can change. Slice 2 must decide what locks once an account has movements.
- **Why:** any mistake can be fixed before real use, and today nothing depends on an account.
- **Alternatives:** lock type and currency from the start; edit only balance and date.
- **AI SDLC importance: High.** The spec names the question it leaves open and who must answer it, so the next slice cannot miss it.

## Design and UX/UI decisions

### D8
**A notice when the type changes**
- **What:** the balance stays, and a text asks to check it.
- **Why:** the same number means money available in a savings account and money owed on a card.
- **Alternatives:** keep it silently; clear the balance; reverse the sign.
- **AI SDLC importance: High.** Both signs are valid, so no check can catch this mistake. Only the person knows.

### D9
**Deleting is out of the way, and Cancel has the focus**
- **What:** the button is inside the edit dialog, and the question names the account.
- **Why:** deleting cannot be undone. Pressing Enter twice only cancels.
- **Alternatives:** a button on each row; an undo; archiving.
- **AI SDLC importance: Medium.** Ask of every destructive action: what is the easiest way to do it by accident?

## Architectural decisions

### A8
**One form and one set of rules for adding and editing**
- **What:** `AccountForm` takes an optional account, and both API actions call `read_account`.
- **Why:** a rule changed in one place changes in both.
- **Alternatives:** a separate edit form; a separate set of checks.
- **Trade-off:** the form has a few "if editing" choices.
- **AI SDLC importance: High.** Agents copy code easily, and copies drift apart.

## Security decisions

### S8
**A deleted account's number is never reused**
- **What:** the database is told not to reuse ids (`sqlite_autoincrement`).
- **Why:** by default, SQLite can give a new account the number of a deleted one. An old browser tab could then change the wrong account.
- **Alternatives:** random ids; a version number on each account.
- **Trade-off:** data files made before this change must be recreated to get the protection.
- **AI SDLC importance: High.** Found by asking what an old tab could do, not by a failing test. The risk was then proven with a small experiment.

## Testability and maintainability decisions

### T9
**Focus is tested in a real browser**
- **What:** Playwright edits and deletes with the keyboard, and checks where the focus lands.
- **Why:** after a deletion the focus was lost. The simulated browser did not notice.
- **Alternatives:** check it by hand.
- **AI SDLC importance: High.** This is the second slice in a row where only the real browser found a focus bug.

## New reusable rules
1. When a value can change meaning, tell the user, because no check can. ([D8](#d8))
2. For every deletion, ask what still points to the deleted thing. ([S8](#s8))
3. Try the longest allowed text and the narrowest window. Both layout bugs in this slice needed one of them.
4. Test what the page does when the answer is not in the expected format.
