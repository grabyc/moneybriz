# Spec 002d: Balance after each movement

**Status:** v1, approved | **Date:** 2026-12-31

## Goal
The account page shows the account's balance after each movement, so it can be compared line by line with the bank's.

## Non-goals
- Upcoming movements changing the current balance or the totals
- A line marking today
- A balance column anywhere else

## Rules
- Both tables, Movements and Upcoming, have a **Balance** column after Money out and Money in.
- Balance = opening balance + every movement up to and including that one, by date. On the same day, the one added first counts first.
- The order of the rows doesn't change: Movements newest first, Upcoming nearest first.
- The top row of Movements always equals the current balance.
- In Upcoming, it is the **expected** balance, continuing from the current one.
- Display follows spec 001: money owed has a minus sign, is red, and screen readers hear the meaning.

## Examples
Accounts from spec 002a. Today is 15/01/2027.
- Main bank: savings, ARS, 100.000,00 on 31/12/2026
- Visa: credit card, ARS, 80.000,00 owed on 31/12/2026

| # | Movements | Balance column, by date |
|---|---|---|
| 1 | Main bank: out 20.000,50 on 05/01; in 50.000,00 on 10/01; out 30.000,00 on 11/01 | 79.999,50; 129.999,50; 99.999,50 |
| 2 | Visa: out 10.000,00 on 05/01; in 4.000,00 on 08/01 | -90.000,00; -86.000,00, both red |
| 3 | After 2, out 10.000,00 on 20/01 and on 20/02 | Upcoming: -96.000,00; -106.000,00. Current stays -86.000,00 |
| 4 | After 1, add out 10.000,00 on 07/01 | 79.999,50; 69.999,50; 119.999,50; 89.999,50 |
| 5 | After 1, change the first to 25.000,50 | 74.999,50; 124.999,50; 94.999,50 |
| 6 | After 1, delete the 10/01 income | 79.999,50; 49.999,50 |
| 7 | Main bank: out 60.000,00, then in 5.000,00, both on 05/01 | 40.000,00; 45.000,00 |
| 8 | Main bank: out 100.000,00 on 05/01; out 5.000,50 on 06/01 | 0,00, not red; -5.000,50, red |

## Acceptance checks
- [x] AC1: All 8 examples pass as automated tests.
- [x] AC2: The top row of Movements equals the current balance in every example.
- [x] AC3: The column updates on the page after adding, editing or deleting a movement.
- [x] AC4: `docs/architecture/` describes the change.

## Owner decisions (2026-12-31)

| # | Question | Decision |
|---|---|---|
| D1 | What does the column show for upcoming movements? | The expected balance after each one |
