# Spec 001: Create and list accounts

**Status:** Draft v2, owner decisions applied | **Date:** 2026-12-22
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
| Currency | Required. ARS or USD |
| Opening balance | Required. Zero and negative allowed. At most 2 decimals |
| Opening date | Required. Today or earlier. Defaults to today |

**What the balance means**

| Type | Positive | Negative |
|---|---|---|
| Savings | Money available | Overdraft |
| Credit card | Money **owed** | Credit in the holder's favor |

The list must label a credit card balance as "owed", so debt is never read as savings.

**Unique account:** the nickname alone, ignoring upper/lower case and outer spaces. Two accounts can't share a nickname, even with a different currency or type.

**Amount format:** comma or dot as the decimal separator. Thousands separators are rejected, because `1.234` could mean two different amounts.

## Constraints
- FastAPI backend and React frontend, running locally. The app only accepts connections from the same computer.
- The backend validates every field and returns all errors together. The frontend shows them next to each field and has no validation rules of its own.
- Money is stored as whole cents (integer), never floating point.
- Data is kept in a local file excluded from git.
- Tests and samples use synthetic data only.

## Examples
Today is 2026-12-22. Each example starts with no accounts unless it says otherwise.

| # | Nickname | Type | Currency | Balance | Date | Expected result |
|---|---|---|---|---|---|---|
| 1 | Main bank | Savings | ARS | `150000,50` | 2026-12-01 | Created; stored as 15000050 cents |
| 2 | Main bank | Savings | USD | `200` | 2026-12-01 | After example 1, rejected: nickname already used |
| 3 | Main bank USD | Savings | USD | `200` | 2026-12-01 | After example 1, created; stored as 20000 cents |
| 4 | Overdraft | Savings | ARS | `-500.25` | 2026-12-22 | Created; stored as -50025 cents |
| 5 | Visa ARS | Credit card | ARS | `80000` | 2026-12-22 | Created; stored as 8000000 cents; listed as owed |
| 6 | ` main BANK ` | Credit card | ARS | `0` | 2026-12-22 | After example 1, rejected: nickname already used |
| 7 | Reserve | Savings | ARS | `1.234` | 2026-12-22 | Rejected: use at most 2 decimals and no thousands separator |
| 8 | 1234-5678 | Savings | ARS | `0` | 2026-12-22 | Rejected: use a nickname, not an account number |
| 9 | Reserve | Savings | EUR | `0` | 2026-12-22 | Rejected: currency must be ARS or USD |
| 10 | Reserve | Savings | ARS | `0` | 2026-12-23 | Rejected: date can't be in the future |

## Edge cases
- Nickname with only spaces: rejected as empty.
- Missing type: rejected; no type is preselected.
- Accents and `ñ` are kept as typed.
- Several invalid fields: show every error at once and keep what the user typed.
- Submitting the same form twice: creates one account only.
- No accounts yet: show a short message and a way to create the first one.

## Acceptance checks
- [ ] AC1: All 10 examples pass as automated tests.
- [ ] AC2: Every edge case has an automated test.
- [ ] AC3: The list shows nickname, type, currency, opening balance and date, sorted by currency and then nickname. Credit card balances are labelled "owed".
- [ ] AC4: Accounts are still there after restarting the app.
- [ ] AC5: A rejected account leaves the stored data unchanged.
- [ ] AC6: The app can't be reached from another device on the network.
- [ ] AC7: The data file is excluded from git.

## Owner decisions (2026-12-22)

| # | Question | Decision |
|---|---|---|
| D1 | Can two accounts share a nickname if their currencies differ? | No |
| D2 | Are negative opening balances allowed? | Yes |
| D3 | Can accounts be edited or deleted in this slice? | No. Add editing before real use |
| D4 | Do credit cards count as accounts? | Yes. Purchases increase the balance; the monthly payment is a transfer from a savings account |
