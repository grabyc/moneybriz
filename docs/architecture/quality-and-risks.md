# Architecture: quality and risks

What every part must respect, how quality is checked, and what is not solved yet. Start with the [overview](README.md) if you haven't read it.

1. [Shared rules](#1-shared-rules)
2. [Quality goals](#2-quality-goals)
3. [Risks](#3-risks)
4. [Known gaps and technical debt](#4-known-gaps-and-technical-debt)

## 1. Shared rules

### Money
- Amounts are whole cents, stored as integers. There is no floating point.
- ARS and USD are never added together.
- The page receives amounts as finished text, such as `-80.000,00`, and never calculates with them.
- The backend also says whether an amount is debt. The page never works it out from the text or the sign.

### Errors
| Kind | What happens |
|---|---|
| Something typed is wrong | One message per field, all at once. Nothing is saved |
| The account or movement was deleted meanwhile | A message that it no longer exists |
| An account with movements is deleted | Refused, saying how many movements it has |
| A reconciled movement is deleted, or its direction, date or amount changes | Refused, saying to untick it first. For a transfer, it names the account where it is ticked |
| A movement became a transfer in another tab, or the other way round | Refused, saying to reload the page |
| The app isn't running | The page says so, and keeps what was typed |
| The data is damaged, or the copy fails | The app doesn't start, and the terminal explains how to restore |

### Security and privacy
There is no login, so the protection comes from who can reach the app and its data:

| Threat | Protection | Checked by |
|---|---|---|
| Another device connects | The app listens on `127.0.0.1` only | `test_main.py` |
| A malicious website points its own name at this computer | Unknown host names are refused | `test_safety.py` |
| A malicious website sends requests from your browser | The app accepts only JSON and gives no other site permission, so the browser or the app refuses them | Tried by hand on 2026-12-30. No automated test |
| Real data is published | `data/` is excluded from git, and tests always use another folder | `test_data_folder.py`, `conftest.py` |
| Keys or passwords are published | gitleaks scans the whole git history | CI, `secrets` |
| Account or card numbers are stored by accident | A nickname with 8 or more digits is refused, and so is a payee or note with 8 or more in a row | `test_accounts.py`, `test_movements.py` |

**Not protected:** anyone who uses the same computer account can open the data, which is not encrypted.

### Tests
| Level | Covers | Uses |
|---|---|---|
| pytest | Rules, API, saving and backups | A temporary folder |
| Vitest | The page's behaviour, including failures | A fake API |
| Playwright | The whole app, started with `./start.sh` | A real browser and a temporary folder |
| Client check | The page and the API agree | The generated client |

A change can't be merged until all of them pass. See the [CI guide](../guides/ci.md).

### Accessibility
Every action works with the keyboard, errors are announced by screen readers, and debt is never shown by colour alone.

## 2. Quality goals
Each goal as a situation that can be checked.

| Quality | Situation | Expected | Checked by |
|---|---|---|---|
| Correct | Someone types `150.000,50` | Saved as exactly 15000050 cents, and shown the same way | `test_money.py` |
| Correct | Someone types `0.500`, which could mean two things | Refused with an explanation, never guessed | `test_money.py` |
| Correct | The calculated balance is compared with a bank statement | Exact match on 2 accounts (a target from the brief) | By the owner, by hand. Not done yet |
| Private | Another device tries to connect | No answer | `test_main.py` |
| Recoverable | The data file is damaged | The app doesn't start, and a copy can be restored | `test_backup.py`, `test_restore.py` |
| Correct | One half of a transfer is changed or deleted | The other half always matches, and the net total stays the same | `test_transfers.py` |
| Recoverable | A new version opens data saved before movements existed | Nothing is lost, and movements start empty | `test_movements.py` |
| Recoverable | The wrong copy is restored | The restore can be undone | `test_restore.py` |
| Easy to review | A rule file starts to use web or database code | The build fails | `test_architecture.py` |
| Easy to review | An API field is renamed | The page's build fails and names the line | `client` and `frontend` in CI |
| Easy to run | Someone runs `./start.sh` | The app installs, builds and starts | Playwright |

**No speed goal is set.** With 6 to 12 accounts it hasn't been needed. Slice 3 will import many movements, so its spec should set one.

## 3. Risks

| Risk | Effect | Response |
|---|---|---|
| The computer breaks, or is lost or stolen | All data is lost, and could be read by someone else | Accepted by the owner for copies on the same disk ([S9](../decisions/001b-backup.md#s9)). Encryption hasn't been decided |
| A mistake is noticed after more than 5 days of use | Every daily copy may contain it | Accepted ([F8](../decisions/001b-backup.md#f8)) |
| An AI agent's script reads `data/` | Real data could reach a prompt | Agents are told not to, and Claude Code's file tools are blocked. A script could still do it. The owner decided on 2026-12-30 not to add a sandbox |
| The page is reviewed less strictly, because TypeScript is new to the owner | A mistake goes unnoticed | Rules stay in Python, and components stay simple |
| Plausible but wrong calculations | Wrong balances | Examples worked out by hand before the code is written |

The [brief](../product-brief-moneybriz.md#10-main-risks) lists the product risks.

## 4. Known gaps and technical debt

| Gap | Why it matters | When to decide |
|---|---|---|
| Old tables are updated by a short check for missing columns, not by a numbered list of changes | With a change that converts data, the checks would become hard to follow | Before a change that does more than add a column |
| `backup.py` counts only accounts | The list of copies doesn't say how many movements each one has | Not planned |
| If two tabs edit the same account, the last save wins | A change can be lost without a warning | If it happens in real use |
| FastAPI's `/docs` and `/redoc` load files from the internet | A local app contacts outside services when a developer opens them | Not planned |
| CI doesn't run on `main` after a merge, and branches need not be up to date | Two changes that pass separately could fail together | Not planned |
| Package vulnerabilities are checked by hand | A new one could go unnoticed | Not planned |
| The page has type checks but no linter | Some React mistakes aren't caught | Not planned |
| gitleaks looks for keys, not financial data | A bank export added by mistake would pass | Before slice 3, which handles such files |
| There are no logs besides the terminal | A problem is hard to investigate later | If it happens in real use |

Some of these were first listed in the [slice 0 decisions](../decisions/000-setup.md#known-gaps).
