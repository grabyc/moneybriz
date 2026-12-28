# Spec 001: Create and list accounts

**Status:** v5, approved | **Date:** 2026-12-28
**Brief:** `product-brief-moneybriz.md`, slice 1

## Goal
A household member can create a savings or credit card account with its opening balance and see all accounts in a list. Later slices attach movements to these accounts.

## Non-goals
- Movements, payees, categories, transfers or card payments
- Totals per currency (slice 5)
- Editing or deleting accounts
- Investment accounts, or currencies other than ARS and USD
- Logins

## Fields

| Field | Rule |
|---|---|
| Nickname | Required. 1 to 40 characters after trimming spaces. Fewer than 8 digits in total, so account and card numbers can't be stored by accident |
| Type | Required. Savings or Credit card |
| Currency | Required. ARS or USD. Nothing is preselected |
| Opening balance | Required. Zero and negative allowed. At most 2 decimals, and at most `999.999.999.999,99` either way |
| Opening date | Required. Today or earlier, by the date on the household computer. Defaults to today |

**What the balance means**

| Type | Positive | Negative |
|---|---|---|
| Savings | Money available | Overdraft |
| Credit card | Money **owed** | Credit in the holder's favor |

**How the list shows it:** money the holder owes has a minus sign and is red: a card balance that is owed, or an overdrawn savings account. Everything else is black with no sign: available, in the holder's favor, or zero. The sign keeps the meaning clear in black and white. There is no visible label, but text that only screen readers announce says the same in words.

This is only about display. Typed and stored amounts follow the table above, so a card debt typed as `80.000` is stored as positive and shown as `-80.000,00`.

| Type | Stored cents | Shown | Colour | Announced |
|---|---|---|---|---|
| Savings | 15000050 | `150.000,50` | Black | available |
| Savings | -50025 | `-500,25` | Red | overdrawn |
| Credit card | 8000000 | `-80.000,00` | Red | owed |
| Credit card | -500000 | `5.000,00` | Black | in your favor |
| Either | 0 | `0,00` | Black | (nothing) |

**Which moment it describes:** the end of the opening date, like the closing balance on a bank statement. Later slices count movements from the next day on.

**Unique account:** the nickname alone, ignoring upper/lower case and outer spaces. Two accounts can't share a nickname, even with a different currency or type. Accented capitals count as the same letter (`ÑANDÚ` and `ñandú`), but a missing accent makes a different nickname (`Café` and `Cafe`).

**Amount format when typing:** comma for decimals, dot for thousands. A dot never means decimals, so every amount has one meaning.
- Thousands dots are optional, but if used, they must separate every group of three digits.
- A minus sign in front makes the amount negative.
- A whole part that starts with 0 can't have thousands dots: `0.500` is rejected, because it looks like half a unit and would otherwise be saved as 500.
- Outer spaces are ignored. Currency signs, `+`, inner spaces and incomplete amounts such as `,50` or `5,` are rejected.

**Date format when typing:** day, month and four-digit year, such as `28/12/2026`. It is the same on every computer, whatever its settings.
- Leading zeros are optional: `1/12/2026` is 1 December.
- Outer spaces are ignored. Any other format is rejected.

**Display format:** amounts as `150.000,50` and dates as `01/12/2026`. Screens are in English.

## Screens
- **List:** the main page. Accounts are grouped under a heading per currency, ARS first. A currency with no accounts has no heading.
- **Form:** opens in a dialog from an "Add account" button. Field order: nickname, type, currency, opening balance, opening date.
- **Help under the balance field** always shows an example (`150.000,50`) and changes with the type:
  - Savings: "Money in the account. Start with - if it is overdrawn."
  - Credit card: "Amount you owe, without installments still to come. Start with - if the bank owes you. The list shows what you owe with a minus sign."
- **Date field:** a text field with a button that opens a calendar. Picking a day fills in the field and closes the calendar.
  - The calendar opens on the date in the field, or on today if the field can't be read as a date.
  - It has menus for month and year, and weeks start on Sunday.
  - Future days can be picked, but the backend rejects them when saving, so the rule exists in one place.
- **Help under the date field:** "The balance at the end of this day."
- **After saving:** the dialog closes and the new account appears in the list.
- **Keyboard:** everything works without a mouse, and Esc closes the dialog. When the calendar is open, Esc closes only the calendar.

## Constraints
- FastAPI backend and React frontend, running locally. The app only accepts connections from the same computer.
- The backend validates every field and returns all errors together. The frontend shows them next to each field and has no validation rules of its own.
- Money is stored as whole cents (integer), never floating point.
- Data is kept in a local file excluded from git. Automated tests never use that file.
- Tests and samples use synthetic data only.

## Examples
Today is 22/12/2026. Balances and dates are shown as typed. Each example starts with no accounts unless it says otherwise.

| # | Nickname | Type | Currency | Balance | Date | Expected result |
|---|---|---|---|---|---|---|
| 1 | Main bank | Savings | ARS | `150000,50` | `01/12/2026` | Created; stored as 15000050 cents |
| 2 | Main bank | Savings | USD | `200` | `01/12/2026` | After example 1, rejected: nickname already used |
| 3 | Main bank USD | Savings | USD | `200` | `01/12/2026` | After example 1, created; stored as 20000 cents |
| 4 | Overdraft | Savings | ARS | `-500,25` | `22/12/2026` | Created; stored as -50025 cents |
| 5 | Visa ARS | Credit card | ARS | `80000` | `22/12/2026` | Created; stored as 8000000 cents; listed as `-80.000,00` in red |
| 6 | ` main BANK ` | Credit card | ARS | `0` | `22/12/2026` | After example 1, rejected: nickname already used |
| 7 | Reserve | Savings | ARS | `1.23` | `22/12/2026` | Rejected: a dot separates thousands, a comma separates decimals |
| 8 | 1234-5678 | Savings | ARS | `0` | `22/12/2026` | Rejected: use a nickname, not an account number |
| 9 | Reserve | Savings | EUR | `0` | `22/12/2026` | Rejected: currency must be ARS or USD |
| 10 | Reserve | Savings | ARS | `0` | `23/12/2026` | Rejected: date can't be in the future |
| 11 | Reserve | Savings | ARS | `150.000,50` | `22/12/2026` | Created; stored as 15000050 cents |
| 12 | Reserve | Savings | ARS | `1.234` | `22/12/2026` | Created; stored as 123400 cents |
| 13 | Reserve | Savings | ARS | `-500.25` | `22/12/2026` | Rejected: a dot separates thousands, a comma separates decimals |
| 14 | Reserve | Savings | ARS | `10,505` | `22/12/2026` | Rejected: use at most 2 decimals |
| 15 | Reserve | Savings | ARS | `1.000.000.000.000` | `22/12/2026` | Rejected: amount is too large |
| 16 | Visa USD | Credit card | USD | `-5.000` | `22/12/2026` | Created; stored as -500000 cents; listed as `5.000,00` in black |

## Edge cases
- Nickname with only spaces: rejected as empty.
- Amount `0.500`: rejected with the same message as example 7.
- Dates `12/28/2026`, `28/12/26`, `2026-12-28` and `30/02/2026`, or no date: rejected with "Enter a date such as 28/12/2026."
- Missing type or currency: rejected; neither is preselected.
- Accents and `ñ` are kept as typed.
- Several invalid fields: show every error at once, keep what the user typed, and move to the first wrong field.
- Submitting the same form twice: creates one account only.
- No accounts yet: show a short message and a way to create the first one.
- The app can't be reached while loading the list or saving: show a message. When saving, keep the dialog open with what the user typed.

## Acceptance checks
- [x] AC1: All 16 examples pass as automated tests.
- [x] AC2: Every edge case has an automated test.
- [x] AC3: The list shows nickname, type, currency, opening balance and date, under a heading per currency and sorted by nickname, ignoring upper/lower case and accents. Signs, colours and announced text follow the table in "What the balance means".
- [x] AC4: Accounts are still there after restarting the app.
- [x] AC5: A rejected account leaves the stored data unchanged.
- [x] AC6: The app can't be reached from another device on the network.
- [x] AC7: The data file is excluded from git, and automated tests use a temporary file instead.

## Owner decisions (2026-12-22)

| # | Question | Decision |
|---|---|---|
| D1 | Can two accounts share a nickname if their currencies differ? | No |
| D2 | Are negative opening balances allowed? | Yes |
| D3 | Can accounts be edited or deleted in this slice? | No. Add editing before real use |
| D4 | Do credit cards count as accounts? | Yes. Purchases increase the balance; the monthly payment is a transfer from a savings account |

## Owner decisions (2026-12-26)

| # | Question | Decision |
|---|---|---|
| D5 | Which language and number style? | English screens, with `150.000,50` and `01/12/2026` |
| D6 | What if an opening balance is entered wrong? | D3 stays: editing comes in its own spec, before real use |
| D7 | Where does the form appear? | In a dialog over the list |
| D8 | How is debt shown? | Replaced by D15. Was: by colour only, red for owed and black for in favor. Screen readers also get it in words |
| D9 | Which amounts can be typed? | Accounting format: dot for thousands, comma for decimals |
| D10 | How many accounts are expected? | 6 to 12, so the list is grouped by currency |
| D11 | When are the safety gaps fixed? | Before this slice, in spec 000a |
| D12 | Does a card's opening balance include installments still to come? | No. The help text says so |
| D13 | Is the opening balance from the start or the end of the day? | The end. Movements count from the next day |
| D14 | How is the opening date entered? | Replaced by D17. Was: with the browser's own date picker. It chooses the order of day and month from the computer's settings, so it can differ from the list. Accepted trade-off |

## Owner decisions (2026-12-28)

| # | Question | Decision |
|---|---|---|
| D15 | How is debt shown so that black-and-white prints stay clear? | With a minus sign, and still in red. Applies to card debt and overdrawn savings |
| D16 | Does the form change too? | No. A card debt is still typed as a positive amount, as on the statement. The help text says the list adds the sign |
| D17 | How is the opening date entered, so that it looks the same on every computer? | Typed day first, or picked from the app's own calendar. The format is fixed in the app, with no settings screen |
| D18 | Which day starts the week in the calendar? | Sunday |
