# Slice 2b decisions and lessons

**Spec:** `specs/002b-transfers.md` | **Log:** `docs/log/002b-transfers.md` | **Written:** 2027-01-01

Same format as `docs/decisions/000-setup.md`, which explains the fields. The spec's own
decision table (D1 to D7) records what was decided. This file adds the reasons and
alternatives for the ones worth reusing.

## Summary
| ID | Decision | Source | Importance |
|---|---|---|---|
| [A18](#a18) | A transfer is two linked movements | Claude, approved by the owner | High |
| [A19](#a19) | Converting must be asked for explicitly | Claude (build) | Medium |
| [F13](#f13) | Money below zero is shown, not announced | Owner | Medium |
| [T15](#t15) | Every balance check also compares the two halves | Claude (build) | High |

## Architectural decisions

### A18
**A transfer is two linked movements**
- **What:** each transfer is one movement in each account. Both have the same `transfer_id`, a new column that is empty for other movements.
- **Why:** balances, totals, upcoming movements and account locks work without changes, and each half has its own Reconciled mark.
- **Alternatives:** a separate table with one row per transfer. Nothing is stored twice, but every balance and list would have to combine two tables.
- **Trade-off:** date, amount and note are stored twice, so the two halves could disagree. One function, `_fill_in` in `storage.py`, writes both, always in the same save. The address for normal movements refuses to edit half a transfer.
- **Going back:** an older version of the app opens the file, but shows transfers without a payee, and could delete only one half.
- **AI SDLC importance: High.** The shape of the data decides how much code changes later. Ask for the alternative and its cost before approving the plan, because it's expensive to change once real data exists.

### A19
**Converting must be asked for explicitly**
- **What:** turning a movement into a transfer, or back, needs `convert=true` in the request. Otherwise the app refuses, and says to reload the page.
- **Why:** converting back deletes the other half. A form left open in another tab could do that without anyone noticing.
- **Alternatives:** let the last save win, as with other edits.
- **AI SDLC importance: Medium.** "The last save wins" is fine for one field, but not when a save deletes something in another account. Ask what an old form can destroy.

## Functional decisions

### F13
**Money below zero is shown, not announced**
- **What:** a transfer larger than the balance is saved without a question or a message. The balance is red with a minus sign.
- **Why:** the payment already happened at the bank, so the app only records it. It can be edited later.
- **Alternatives:** a message by the balance, which the brief asked for; a question before saving.
- **Trade-off:** a mistyped amount is easier to miss.
- **AI SDLC importance: Medium.** This replaced a rule in the brief. When an answer contradicts an earlier document, update the document in the same change, or the next agent follows the old rule.

## Testability and maintainability decisions

### T15
**Every balance check also compares the two halves**
- **What:** the tests read balances through one helper. It also checks in the data file that both halves of each transfer match, and that the net total hasn't moved.
- **Why:** storing something twice is the main risk of A18, and any kind of change could break it.
- **Alternatives:** one separate test for the halves, which would cover only the changes it thinks of.
- **AI SDLC importance: High.** When a design has a known weak point, build the check into the helper that every test uses.
