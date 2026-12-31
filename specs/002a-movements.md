# Spec 002a: Record income and spending

**Status:** v1, approved | **Date:** 2026-12-31

## Goal
A household member can record money going out of or into an account, and see its movements and current balance.

## Non-goals
- Transfers and card payments (2b), import (3), payee rules (4), reports (5)
- Repeating a movement or creating installments automatically
- Changing the category list in the app
- Moving a movement to another account: delete it and add it again

## Fields

| Field | Rule |
|---|---|
| Direction | Required: Money out or Money in. Nothing preselected |
| Date | Required, day first. Defaults to today. After the account's opening date, and at most 5 years ahead |
| Amount | Required, in the account's currency. Same format and maximum as spec 001. More than zero, without a sign |
| Payee | Required, up to 60 characters. Suggests payees used before in any account, ignoring capitals |
| Category | Required, from the list for that direction |
| Note | Optional, up to 200 characters |

Payee and note refuse 8 or more digits in a row, ignoring spaces and dashes, so account and card numbers aren't stored.

**Categories**
- Money out: Groceries, Eating out, Housing, Utilities and phone, Transport, Health, Education, Clothing, Leisure and travel, Gifts, Other, Not spending
- Money in: Salary, Refund, Other income, Not income

"Not spending" and "Not income" change the balance, but later reports leave them out. Example: buying USD with ARS.

## Balance
- Savings: money in raises it, money out lowers it.
- Credit card: money out raises what is owed, money in lowers it.
- Current balance = opening balance + movements dated up to today.
- A future movement is "Upcoming". It counts by itself from its date.
- Display follows spec 001: money owed has a minus sign and is red.

## Screens
- The account list shows the current balance instead of the opening one.
- Choosing an account opens its page: current balance, opening balance and date, Upcoming (nearest first), then movements (newest first; on the same day, last added first).
- Each account page has its own address, so Back and reload work.
- Movements are added, edited and deleted as accounts are: in a dialog, with Delete inside Edit and a question before deleting.

## Accounts with movements
Upcoming movements count too.
- Type and currency can't change. The other fields can.
- The opening date must stay before the first movement.
- The account can't be deleted. The app says how many movements it has.

## Existing data
Accounts and older backups keep working. Movements start empty.

## Examples
Main bank: savings, ARS, 100.000,00 on 31/12/2026.
Visa: credit card, ARS, 80.000,00 owed on 31/12/2026.
Today is 15/01/2027, except in example 7.

| # | Action | Result |
|---|---|---|
| 1 | Main bank: out 20.000,50, Groceries, 05/01 | 79.999,50 |
| 2 | Then in 50.000,00, Salary, 10/01 | 129.999,50 |
| 3 | Then out 30.000,00, Not spending, 11/01 | 99.999,50 |
| 4 | Visa: out 10.000,00, Clothing, 05/01 | -90.000,00, red |
| 5 | Then in 4.000,00, Refund, 08/01 | -86.000,00, red |
| 6 | Then out 10.000,00, Clothing, 20/01 | Upcoming; still -86.000,00 |
| 7 | After 6, open the app on 20/01 | -96.000,00; no longer Upcoming |
| 8 | After 3, change example 1 to 25.000,50 | 94.999,50 |
| 9 | Then delete the salary | 44.999,50 |
| 10 | Then out 50.000,00, Housing, 12/01 | -5.000,50, red |
| 11 | Main bank: date 31/12/2026 | Refused: not after the opening date |
| 12 | Amount 0, or -500 | Refused |
| 13 | No payee and no category | Refused, one message for each |
| 14 | After 3, change Main bank to Credit card or USD | Refused |
| 15 | After 3, delete Main bank | Refused: it has 3 movements |
| 16 | After 3, change the opening date to 05/01/2027 | Refused |
| 17 | A data file from before this slice, with 2 accounts | Both still there, no movements |

## Edge cases
- Changing the direction in the form clears the category.
- A movement or account deleted in another tab: says it no longer exists.
- An account without movements: a short text invites you to add the first.

## Acceptance checks
- [x] AC1: All 17 examples pass as automated tests.
- [x] AC2: Every edge case has an automated test.
- [x] AC3: ARS and USD are never added together.
- [x] AC4: Add, edit and delete work with only the keyboard, in a real browser.
- [x] AC5: `docs/architecture/` describes the new table and page.

## Owner decisions (2026-12-31)

| # | Question | Decision |
|---|---|---|
| D1 | Which spending categories? | The 11 listed above |
| D2 | Can the list change in the app? | Not yet. It comes with the app |
| D3 | How is the payee entered? | Typed, with suggestions from earlier movements |
| D4 | What locks once an account has movements? | Type and currency |
| D5 | How is income classified? | With its own short list |
| D6 | How is a refund recorded? | As income, with its own category. Accepted trade-off: the spending category stays too high by the refunded amount |
| D7 | How is money recorded that isn't spending or income? | With the categories Not spending and Not income |
| D8 | Can an account with movements be deleted? | No. Its movements must be deleted first |
| D9 | Can a movement have a future date? | Yes. It is shown apart as Upcoming, and counts only from its date |
| D10 | What happens when that date arrives? | It counts by itself. Accepted trade-off: if the payment is late, the balance differs from the bank until someone edits it |
| D11 | Where are movements shown? | On one page per account |
| D12 | Is there a note? | Yes, optional |
| D13 | What happens to existing data? | No update code. Existing tables don't change and the new one is added by itself, so accounts and older backups keep working. A later change to an existing table needs a new decision |
