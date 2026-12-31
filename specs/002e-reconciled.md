# Spec 002e: Reconciled movements

**Status:** v1, approved | **Date:** 2026-12-31

## Goal
Mark each movement that has been checked against the bank's statement. The statement itself is checked outside the app.

## Non-goals
- Importing or storing statements
- A reconciled balance
- Marking several movements at once, or filtering by mark
- Recording when or by whom a movement was marked
- Locking the account's opening balance

## Rules
- **Movements** has a last column, **Reconciled**, with a checkbox in each row, before Edit. One click saves it, without a question.
- Every new movement starts as not reconciled.
- Upcoming movements can't be reconciled, because the bank hasn't recorded them yet. Their table has no such column.
- The mark never changes a balance or a total.

**While a movement is reconciled:**
- Its direction, date and amount can't change. The edit form shows them as text and explains why.
- Payee, category and note can still change.
- It can't be deleted. The app says to untick it first.

**Existing data:** the first start adds the column, and every existing movement starts as not reconciled. The same happens after restoring an older copy.

## Examples
Main bank: savings, ARS, 100.000,00 on 31/12/2026. Today is 15/01/2027.
Movements: groceries, out 20.000,50 on 05/01; rent, out 30.000,00 on 20/01.

| # | Action | Result |
|---|---|---|
| 1 | Add the groceries | Not reconciled |
| 2 | Tick it, then reload | Reconciled. The balance is still 79.999,50 |
| 3 | After 2, change the amount to 25.000,50 | Refused |
| 4 | After 2, change the date to 06/01, or the direction to Money in | Refused, with a message for each field |
| 5 | After 2, change the payee, category and note | Saved, still reconciled |
| 6 | After 2, delete it | Refused |
| 7 | After 2, untick it, then change the amount to 25.000,50 | Saved. The balance is 74.999,50 |
| 8 | After 7, delete it | Deleted |
| 9 | Mark the rent, which is upcoming | Refused |
| 10 | Open a data file from before this change, with 2 movements | Both there, not reconciled, same balance |
| 11 | Restore a copy from before this change, and start | Same as 10 |

## Edge cases
- Ticked in one tab while its edit form is open in another: saving a new amount is refused.
- Movement deleted in another tab: ticking says it no longer exists.
- App stopped: ticking shows a message, and the checkbox keeps its saved value.
- Update interrupted: the data stays as it was, and the next start tries again.

## Acceptance checks
- [x] AC1: All 11 examples pass as automated tests.
- [x] AC2: Every edge case has an automated test.
- [x] AC3: Ticking and unticking work with only the keyboard, in a real browser, and the focus stays on the checkbox.
- [x] AC4: `docs/architecture/` describes the new column and how existing data is updated.

## Owner decisions (2026-12-31)

| # | Question | Decision |
|---|---|---|
| D1 | How is a movement marked? | With a checkbox in its row |
| D2 | What if a reconciled movement is edited or deleted? | Direction, date, amount and deletion are locked until it is unticked |
| D3 | Is there a reconciled balance? | Not now |
| D4 | What happens to existing data? | The app updates the table by itself at start. Replaces D13 of spec 002a. Accepted trade-off: if today's copy already exists, no new one is made just before the update |
