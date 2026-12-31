# Product Brief: MoneyBriz

**Status:** Draft v0.9, 2026-12-31 | **Owner:** Gabriel Raby
**Purpose:** First AI SDLC pilot project

> Based on the owner's interview answers. Items marked **[A]** are still assumptions.
> **Changed from v0.8:** version 1 defined as a desktop version; a mobile phone version will be considered in the future. One net total per currency replaces the rule that never added money available and money owed.

## 1. Summary
A local tool that records household spending with little typing, keeps payees and categories tidy, and shows spending and account balances per currency.

**Version 1 is a desktop version:** it is designed for a browser window on a computer. A mobile phone version will be considered in the future.

## 2. Problem
- Recording spending by hand is tedious.
- Classifying spending into categories takes repeated effort.
- The payee list needs constant maintenance.
- There is no single view across accounts.
- ARS and USD are mixed, which makes totals hard to read.

**Today's workaround:** each bank app, another finance app and a spreadsheet, all at once.

**Core problem:** the current finance app works fine, but keeping it up to date takes too much time. The product has to win on time saved, not on features.

**Decision (2026-12-22):** replace the current app. The alternative was a smaller helper that prepares classified movements for it. Accepted trade-off: part of the time goes into rebuilding features that already work.

## 3. Users
The owner and their household, sharing one app on one computer, with no separate logins. Everyone who uses the app can see all the data in it, so household members should agree to that first.

## 4. Goals
**Product**
1. Cut the manual work of recording and classifying spending.
2. Keep one clean payee per real shop or person.
3. Show monthly spending by category, and balances per account, in each currency.

**Learning**
1. Run the full loop (spec, plan, build, verify, review, log) on at least 5 slices.
2. Finish with a tested spec template, a `CLAUDE.md` and a log that can support a team pilot.

## 5. Non-goals for version 1
- No bank connections and no storage of bank credentials
- No payments, transfers or investment advice
- No interest tracking, savings goals or budgets (candidates for version 2)
- No investment accounts, including tracking USD bought with ARS (candidate for a future version)
- No logins or hosting, and no mobile phone version. An online version, usable from any device, is planned as a future release with its own spec
- No automatic currency conversion

## 6. Version 1 scope

| Slice | Outcome | Main check |
|---|---|---|
| 0 | Project setup: a test page that gets its text from the API, with CI | One command starts the app; CI blocks a merge when a test fails |
| 1 | Create and list savings and credit card accounts (nickname, type, currency, opening balance) | Invalid or duplicate accounts are rejected |
| 2a | Record income and spending by hand (date, amount, payee, category) | Spending lowers a savings balance and raises a credit card balance, to the cent |
| 2b | Record transfers, including credit card payments | A card payment lowers both balances and adds nothing to spending |
| 3 | Import movements from a file | Importing the same file twice adds nothing |
| 4 | Payee rules: map bank descriptions to one payee with a default category | Known variants of a name map to the same payee |
| 5 | Monthly spending by category, and balances per currency | Transfers and "not spending" movements are left out of spending |
| 6 (AI) | Suggest payee and category for movements no rule matches | Agreement with a hand-labelled set; user confirms each suggestion |

**Rules**
- Moving money between own accounts is a **transfer**, not spending. Both accounts must have the same currency.
- A **credit card** is an account whose positive balance is money owed. Purchases increase it and count as spending on the purchase date. The monthly payment is a transfer from a savings account.
- **Installment purchases** count month by month: each installment increases the card balance and counts as spending in its own month. Until the scheduler exists, each installment is recorded by hand.
- The card balance therefore leaves out installments still to come. An opening card balance should leave them out too.
- **Card payments never convert currency.** USD card spending needs its own USD credit card account, paid from a USD savings account.
- **A card payment larger than the savings balance is allowed.** The savings account goes negative and shows a warning until income or a transfer from another account covers it.
- Each account shows money available or money owed. Each currency also has one net total: savings minus what is owed on cards.
- Buying USD with ARS is not a transfer. It belongs to a future investment account. **[A4]** Until then, record it as **"not spending"**: it changes the account balance but stays out of spending totals.
- ARS and USD are always shown separately, never added together.
- The model only suggests labels. All arithmetic stays in ordinary, tested code.

**Future slice: transaction scheduler.** Stores installments and any other future payment or income. Not yet placed in the 5-week plan. **[A5]** Scheduled items don't change balances or spending until they are due, and are shown separately as upcoming.

**Dependency:** the banks and the current app can export movements, but the format is unknown. Check it before the slice 3 spec. CSV or Excel suits slice 3; PDF only would need a separate, riskier parsing slice.

## 7. Constraints
- **Time:** 10 hours a week for 5 weeks **[A1]**, about 50 hours. If time runs short, cut slice 6 first.
- **Stack:** web app with a FastAPI backend, SQLite, and a React, TypeScript and Vite frontend. Validation and calculations stay in Python.
- **Tooling:** Claude and Claude Code under existing licenses. Slice 6 may need separately billed API access; confirm before starting it.
- **Hosting:** one shared household computer, local only.

## 8. Data and security rules
- Repo, tests, specs and prompts use **synthetic data only**.
- Real data stays in a local file excluded from git, with a backup.
- Never store full account numbers, passwords or tokens. Use a nickname per account.
- Money is stored as integers or decimals, never floating point.
- Before slice 6, decide whether real descriptions may be sent to a model. Default: no. They can reveal household members' habits.

## 9. Success criteria (after 5 weeks)

| Type | Measure | Target [A3] |
|---|---|---|
| Product | Calculated balance vs. bank statement | Exact match on 2 accounts |
| Product | Movements classified without typing | At least 70% |
| Product | Weekly time to record and classify | Half of today's; time one week before slice 2 |
| Product | Real use | Used in at least 3 different weeks |
| Learning | Slices with a complete log entry | 100% |
| Learning | Defects found after merge | Every one recorded, with its cause |

**Stop or rethink if:** after slice 4, the current finance app or spreadsheet is still faster.

## 10. Main risks

| Risk | Response |
|---|---|
| Rebuilding an app that already works | Time one week with the current app before slice 2; compare after slice 4 |
| Exports are hard to read (PDF, inconsistent layouts) | Check real files first; otherwise use faster manual entry for slice 3 |
| Real financial data leaks into the repo or prompts | Synthetic data, git exclusion, secret scan in CI |
| Plausible but wrong calculations | Examples worked out by hand before the code is written |
| TypeScript is new to the owner, so frontend review is weaker and slower | Keep logic in Python; keep components simple; log frontend review time separately |
| Scope grows into a full finance suite | Non-goals above; one slice at a time |

## 11. Open questions
1. Should history from the current finance app be brought over, or start fresh?
2. Which export formats do the banks and the current app offer, and which columns do they include?
3. How many accounts are there, and which currencies besides ARS and USD, if any?
4. Which 8 to 12 spending categories does the household need?
5. Before the scheduler spec: does a due item post by itself, or does someone confirm it first?