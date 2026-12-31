# Spec 002c: Total per currency

**Status:** v1, approved | **Date:** 2026-12-31

## Goal
The account list shows how much the household has in each currency, after what it owes.

## Non-goals
- Converting currencies, or a combined ARS and USD total
- Archived accounts
- Upcoming movements in the balance

## Rules
- Each currency's table ends with a row called **Total**, even with a single account.
- Total = savings balances − what is owed on cards. It equals the sum of the amounts shown in the column.
- It uses current balances (spec 002a), so upcoming movements don't count yet.
- A negative total has a minus sign and is red. Screen readers hear "owed", or "available" when it is positive.
- A currency without accounts shows no table and no total.

## Examples
Amounts are current balances, in ARS unless noted.

| # | Accounts | Total |
|---|---|---|
| 1 | Main bank 100.000,00; Visa owes 86.000,00 | 14.000,00 |
| 2 | Example 1, plus Dollars with USD 500,00 | ARS 14.000,00; USD 500,00 |
| 3 | Main bank 100.000,00; Visa owes 120.000,00 | -20.000,00, red |
| 4 | Main bank overdrawn by 5.000,50; Visa owes 86.000,00 | -91.000,50, red |
| 5 | Main bank 100.000,00; the bank owes 5.000,00 on Visa | 105.000,00 |
| 6 | Main bank 100.000,00; Visa owes 100.000,00 | 0,00, not red |
| 7 | Only Visa, owes 86.000,00 | -86.000,00, red |
| 8 | Example 1, plus an upcoming purchase of 10.000,00 on Visa | 14.000,00 |

## Acceptance checks
- [x] AC1: All 8 examples pass as automated tests.
- [x] AC2: ARS and USD are never added together.
- [x] AC3: The total updates after adding, editing or deleting an account or movement.
- [x] AC4: `docs/architecture/` describes the change.

## Owner decisions (2026-12-31)

| # | Question | Decision |
|---|---|---|
| D1 | What does the total add up? | One net total: what is left after paying every card |
| D2 | Is it shown for a single account? | Yes, always |
| D3 | Where is it shown? | In the last row of each currency's table |
