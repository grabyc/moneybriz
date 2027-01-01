# Spec 002b: Transfers and card payments

**Status:** v1, approved | **Date:** 2027-01-01

## Goal
Record money moved between two of the household's accounts once, and see it in both.

## Non-goals
- Converting currency, two dates, fees, or repeating transfers
- Finding duplicates
- Importing (3), payee rules (4), reports (5)

## Recording
The movement form offers a third choice: **Transfer**. It replaces payee and category with **From** and **To**.

| Field | Rule |
|---|---|
| From, To | Required and different, both in the same currency. One must be the account whose page is open, filled in as From at first |
| Date | One date, after the opening date of both accounts, and at most 5 years ahead |
| Amount, Note | As in any movement |

- Any pair of account types is allowed. A card payment is a transfer from savings to a card.
- From and To list only accounts in this currency. If there is no other, the form says so.
- A transfer may leave any balance below zero. It saves without asking.

## In each account
- Each list shows it with category **Transfer** and payee **To Visa** or **From Main bank**. Renaming an account changes these texts.
- It lowers savings when money leaves and raises them when it arrives. For a card it's the opposite: paying lowers what is owed.
- It never counts as spending or income, and never changes the net total.
- Its texts are never suggested as payees.
- In each account it counts as a movement for the existing locks: type, currency, opening date and deletion.

## Changing it
- Editing or deleting it from either account changes both. The delete question says so.
- **Reconciled** is separate in each account. While either side is ticked, the accounts, date and amount are locked, and it can't be deleted or converted. The message names the ticked account. The note can change.
- **Movement to transfer:** keeps the date, amount and note, and loses the payee and category. Money out fills in From, and Money in fills in To. If the same transfer was also recorded in the other account, that movement stays until someone deletes it. The form says so.
- **Transfer to movement:** stays only in the account whose page is open, and asks for payee and category.

**Existing data:** older data files and copies keep working. Their movements don't change.

## Examples
On 31/12/2026: Main bank 100.000,00 and Reserve 20.000,00 (savings, ARS); Visa 80.000,00 owed (credit card, ARS); Dollars 500,00 (savings, USD). The ARS net total is 40.000,00. Today is 15/01/2027.

| # | Action | Result |
|---|---|---|
| 1 | Main bank to Visa, 50.000,50, 05/01 | Main bank 49.999,50; Visa -29.999,50; total still 40.000,00 |
| 2 | After 1, see both lists | "To Visa" and "From Main bank", category Transfer |
| 3 | After 1, on Main bank's page: from Reserve, 5.000,00, 06/01 | Main bank 54.999,50; Reserve 15.000,00 |
| 4 | Then Main bank to Visa, 60.000,00, 07/01 | Saved without asking. Main bank -5.000,50, red; Visa 30.000,50 in your favor; total still 40.000,00 |
| 5 | From and To the same | Refused |
| 6 | Main bank to Dollars | Refused |
| 7 | On Main bank's page: Reserve to Visa | Refused |
| 8 | Date 31/12/2026, or not after the other account's opening date | Refused |
| 9 | Main bank to Visa, 20/01 | Upcoming in both; balances unchanged |
| 10 | After 1, on Visa's page: change to 40.000,00 | Main bank 60.000,00; Visa -40.000,00 |
| 11 | After 1, tick it in Main bank | Visa's side stays unticked |
| 12 | After 11, from either page: change amount, date or account; delete; convert | Refused |
| 13 | After 11, change the note | Saved, and seen in both |
| 14 | After 1, delete it on Visa's page | Gone from both: 100.000,00 and -80.000,00 |
| 15 | After 1, rename Visa to Visa Gold | Main bank shows "To Visa Gold" |
| 16 | Main bank: out 50.000,50, Not spending, 05/01; then convert it to a transfer to Visa | Same as 1 |
| 17 | After 1, on Main bank's page: change to Money out, Groceries | Main bank 49.999,50; Visa -80.000,00 |
| 18 | After 1, delete Visa, or change its currency | Refused |
| 19 | Open a data file, or restore a copy, from before this slice | Same movements, marks and balances |

## Edge cases
- The transfer or either account was deleted in another tab: says it no longer exists.
- One side is ticked in one tab while the edit form is open in another: a new amount is refused.
- The app stops while saving: both sides are saved, or neither.

## Acceptance checks
- [x] AC1: All 19 examples pass as automated tests.
- [x] AC2: Every edge case has an automated test.
- [x] AC3: Record, edit, convert and delete work with only the keyboard, in a real browser.
- [x] AC4: `docs/architecture/` describes the change to the data and how existing data is updated.

## Owner decisions (2027-01-01)

| # | Question | Decision |
|---|---|---|
| D1 | Where is a transfer recorded? | In the movement form, as a third choice |
| D2 | One date or two? | One. Accepted trade-off: it may differ by a few days from one of the statements |
| D3 | How is it reconciled? | Each side apart |
| D4 | What happens when savings go below zero? | Nothing is asked or announced. The balance is red with a minus sign, and the transfer can be edited later. Replaces the warning in the brief |
| D5 | Which way does the money go? | From and To, with the open account filled in as From |
| D6 | How does it look in each list? | It names the other account |
| D7 | Can a movement become a transfer, and back? | Yes, both ways |
