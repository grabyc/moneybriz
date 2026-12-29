# Spec 001a: Edit and delete accounts

**Status:** v1, approved | **Date:** 2026-12-29
**Extends:** `specs/001-accounts.md`, whose fields, formats and rules also apply here

## Goal
A household member can correct any detail of an account, or delete one they don't need.

## Non-goals
- Change history, undo, or archiving accounts
- Backups (own spec)
- Rules for accounts with movements. Slice 2 must decide what can still be changed or deleted

## Screens
- **List:** every row has an "Edit" button. Screen readers announce which account it belongs to.
- **Edit dialog:** the same five fields, help texts and rules as in spec 001, already filled in.
  - The balance appears as you would type it. A card debt listed as `-80.000,00` appears as `80.000,00`.
  - If the chosen type differs from the saved one, a notice appears under the balance: "You changed the type. Check that this amount is still right."
  - After saving, the dialog closes and the list shows the changes.
  - Closing without saving discards the changes without asking.
- **Deleting:** a "Delete account" button in the edit dialog asks: "Delete Main bank? This can't be undone." The choices are "Cancel", which has the focus, and "Delete".
- **Keyboard:** everything works without a mouse.

## Examples
Today is 29/12/2026. Each example starts with two ARS accounts dated `01/12/2026`: **Main bank** (savings, `150.000,50`) and **Visa** (credit card, `80.000`).

| # | Action | Expected result |
|---|---|---|
| 1 | Visa: balance to `90.000` | Stored as 9000000 cents; listed as `-90.000,00` in red |
| 2 | Main bank: nickname to `Bank` | Saved; the list has Bank and Visa |
| 3 | Main bank: nickname to `main BANK` | Saved: an account doesn't clash with itself |
| 4 | Visa: nickname to ` MAIN bank ` | Rejected: nickname already used |
| 5 | Main bank: type to Credit card | Notice shown. Saved as 15000050 cents; listed as `-150.000,50` in red |
| 6 | Main bank: currency to USD | Listed under USD as `150.000,50`; the amount isn't converted |
| 7 | Visa: date to `30/12/2026` | Rejected: date can't be in the future |
| 8 | Main bank: empty nickname and balance `1.23` | Both errors shown; the stored account doesn't change |
| 9 | Delete Main bank and confirm | Only Visa remains, also after a restart |
| 10 | Delete Main bank, then cancel | Both accounts remain |
| 11 | After example 9, create Main bank again | Created: the nickname is free |

## Edge cases
- Saving without changes: accepted, and nothing changes.
- The same account edited in two tabs: the last save wins.
- Saving an account deleted in another tab: "This account no longer exists." No other account may change, even one created later.
- Deleting an account that is already gone: the dialog closes and the list updates.
- The app can't be reached: a message appears and the dialog stays open.

## Acceptance checks
- [x] AC1: All 11 examples pass as automated tests.
- [x] AC2: Every edge case has an automated test.
- [x] AC3: A rejected edit or cancelled deletion leaves stored data unchanged.
- [x] AC4: Editing and deleting work with the keyboard alone, in a real browser.

## Owner decisions (2026-12-29)

| # | Question | Decision |
|---|---|---|
| D1 | Which fields can be edited? | All five. Slice 2 decides whether type and currency lock once there are movements |
| D2 | Can accounts be deleted? | Yes, for good, after confirming |
| D3 | How is an account opened for editing? | With an Edit button on each row |
| D4 | Is there a change history? | No |
| D5 | Where is the Delete button? | Inside the edit dialog |
| D6 | What happens to the balance when the type changes? | The number stays, and a notice asks to check it |
| D7 | What happens to unsaved changes when closing? | Discarded without asking, as in the Add dialog |
| D8 | Can a deleted account's internal number be reused? | No, so an old tab can't change another account. Data files made before this spec must be recreated; the current one has only made-up accounts |
