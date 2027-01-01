# Architecture: overview

How MoneyBriz is designed, and why. It describes the app as it is after the first part of slice 2b: accounts, their income and spending, and transfers between them can be recorded, edited and deleted, balances are calculated, and the data has backups.

| You want to know | Read |
|---|---|
| The goals, limits and main ideas | This page |
| The parts, what each may use, and the data model | [Structure](structure.md) |
| What happens at startup, on save and on restore, and where it runs | [Runtime](runtime.md) |
| Which technologies are used, and why | [Tech stack](tech-stack.md) |
| Rules shared by all parts, quality goals, risks and known gaps | [Quality and risks](quality-and-risks.md) |
| How to read the code itself | [Guides](../guides/README.md) |

**On this page**
1. [Goals](#1-goals)
2. [Constraints](#2-constraints)
3. [Context](#3-context)
4. [Main ideas](#4-main-ideas)
5. [Decisions](#5-decisions)
6. [Planned](#6-planned)
7. [About this documentation](#7-about-this-documentation)

## 1. Goals
MoneyBriz helps one household record its spending with little typing, and see its balances in each currency. The [product brief](../product-brief-moneybriz.md) has the full picture.

These qualities shape the design most:

| Quality | What it means here |
|---|---|
| **Correct** | Amounts are exact to the cent, and ARS and USD are never added together |
| **Private** | Financial data stays on the household's computer |
| **Recoverable** | A mistake or a damaged file doesn't mean starting over |
| **Easy to review** | The owner can check code written by an AI agent, and knows Python better than TypeScript |
| **Easy to run** | One command starts it, with no server to manage |

[Quality and risks](quality-and-risks.md#2-quality-goals) says how each one is checked.

**Who it matters to**
| Who | What they need |
|---|---|
| Household members | Correct balances, and a simple app |
| The owner, who also reviews the code | To understand each part, and why it is that way |
| AI agents that write code | Clear limits, and tests that catch mistakes |

## 2. Constraints
| Constraint | Source |
|---|---|
| Desktop version: runs on one shared household computer, in a normal browser window. No hosting, logins or mobile phone version in version 1 | Brief |
| FastAPI, SQLite, React and TypeScript | Brief |
| Validation and calculations stay in Python | Brief, `CLAUDE.md` |
| Real data never enters git, tests, specs or prompts. The repo is public | Brief, `CLAUDE.md` |
| Only this computer may connect | `CLAUDE.md` |
| About 50 hours of work in total | Brief |

## 3. Context
Who uses MoneyBriz, and what it connects to.

```mermaid
flowchart LR
    household["<b>Household member</b><br>Uses a browser on the shared computer"]
    owner["<b>Owner</b><br>Starts the app and restores backups"]
    app["<b>MoneyBriz</b><br>Accounts and balances per currency"]
    banks["<b>Banks and online services</b>"]

    household -->|"records accounts, income,<br>spending and transfers"| app
    owner -->|"runs start.sh and restore.sh"| app
    app -.-x|"no connection, by design"| banks
```

MoneyBriz has no connection to banks, cloud storage or analytics. Everything a household member sees comes from this computer. The internet is needed only to install packages.

There is one exception for developers: FastAPI's `/docs` and `/redoc` pages load files from the internet. See [known gaps](quality-and-risks.md#4-known-gaps-and-technical-debt).

## 4. Main ideas
| Idea | Why |
|---|---|
| **The backend decides, the page displays** | Money rules exist once, in the language the owner reviews best |
| **Rules know nothing about the web or the database** | They can be tested alone, and reused by later slices |
| **The page's API client is generated** | If the API changes, the page's build fails instead of the page breaking later |
| **One program serves both the page and the API** | One address, one command, and less to configure |
| **One file holds all the data** | Nothing to manage, and simple to copy |
| **When in doubt about the data, stop** | The app doesn't start if the data is damaged or today's copy fails |

## 5. Decisions
Each decision is recorded with its reason and the alternatives. These shape the architecture:

| Decision | Record |
|---|---|
| Validation and calculations live in the backend | [A1](../decisions/000-setup.md#a1) |
| Generate the API client from the schema | [A2](../decisions/000-setup.md#a2) |
| FastAPI serves the built frontend | [A3](../decisions/000-setup.md#a3) |
| Build the app through a function with inputs | [A4](../decisions/000-setup.md#a4) |
| Money, rules and storage are separate files | [A6](../decisions/001-accounts.md#a6) |
| The backend sends amounts ready to display | [A7](../decisions/001-accounts.md#a7) |
| One form and one set of rules for adding and editing | [A8](../decisions/001a-edit-accounts.md#a8) |
| A lock on the data, not a check of the port | [A9](../decisions/001b-backup.md#a9) |
| Calculate the current balance, never store it | [A10](../decisions/002a-movements.md#a10) |
| Check and save with the data reserved | [A11](../decisions/002a-movements.md#a11) |
| The page is chosen from the end of the address | [A13](../decisions/002a-movements.md#a13) |
| The list and its totals travel in one answer | [A14](../decisions/002c-totals.md#a14) |
| The app updates an older data file when it starts | [A15](../decisions/002e-reconciled.md#a15) |
| Three concrete design rules, instead of "follow SOLID" | [A16](../decisions/design-rules.md#a16) |
| What the API sends back has its own file | [A17](../decisions/design-rules.md#a17) |
| A transfer is two linked movements | [A18](../decisions/002b-transfers.md#a18) |
| Listen on 127.0.0.1 only, and test it | [S1](../decisions/000-setup.md#s1) |
| A deleted account's number is never reused | [S8](../decisions/001a-edit-accounts.md#s8) |
| Copies stay on the same disk | [S9](../decisions/001b-backup.md#s9) |
| Without a backup, the app does not start | [S10](../decisions/001b-backup.md#s10) |

All of them are in [`docs/decisions/`](../decisions/).

## 6. Planned
None of this exists yet, so the other pages don't describe it. The [brief](../product-brief-moneybriz.md#6-version-1-scope) has the details.

- Turning a movement into a transfer, and back (second part of slice 2b)
- Importing movements from a file (slice 3)
- Payee rules (slice 4)
- Spending by category, and balances per currency (slice 5)
- AI suggestions (slice 6). Before it, the owner decides whether real descriptions may leave the computer. The default is no
- An online version, as a future release
- A mobile phone version, to be considered in the future

## 7. About this documentation
- **[arc42](https://arc42.org/overview)** gives the topics, and the **[C4 model](https://c4model.com/)** gives the levels of the diagrams: context, containers and components. C4's fourth level, code, is left out: it goes out of date quickly, and the code is short.
- **Diagrams** are text, written in [Mermaid](https://mermaid.js.org/). GitHub draws them. To change one, edit the text and check the result in the pull request.
- **When to update:** in the same pull request as any change to the structure, the data model or the stack.

| arc42 topic | Where |
|---|---|
| 1 to 4: goals, constraints, context, strategy | This page, and [Tech stack](tech-stack.md) |
| 5: building blocks | [Structure](structure.md) |
| 6 and 7: runtime, deployment | [Runtime](runtime.md) |
| 8, 10 and 11: shared concepts, quality, risks | [Quality and risks](quality-and-risks.md) |
| 9: decisions | [Above](#5-decisions) |
| 12: glossary | [In the guides](../guides/README.md#4-glossary) |
