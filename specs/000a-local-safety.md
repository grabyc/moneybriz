# Spec 000a: Local safety

**Status:** Approved 2026-12-26 | **Comes before:** spec 001, which creates the first data file

## Goal
Protect the household's data file before it exists: from web pages that try to reach the local app, and from AI agents working in this repo.

## Non-goals
- Logins, encryption or backups
- Protection from other programs or people using the same computer account
- Turning on Claude Code's sandbox

## Why
- The app has no login. A malicious web page can point its own host name at 127.0.0.1 (DNS rebinding) and then read the app's answers through the browser. Checking the requested host name stops this.
- CLAUDE.md tells agents not to open `data/`, but an instruction can be missed. A permission rule is enforced by the tool.

## Rules
1. The app answers only requests addressed to `127.0.0.1` or `localhost`, on any port. Everything else gets status 400. This covers both the API and the page.
2. The repo's Claude Code settings deny reading and editing anything in the top-level `data/` folder.

## Examples
| # | Requested host | Expected result |
|---|---|---|
| 1 | `127.0.0.1:8000` | Answered |
| 2 | `localhost:8000` | Answered |
| 3 | `example.com` | Status 400 |
| 4 | `127.0.0.1.example.com` | Status 400 |

## Known limits of rule 2
- It covers Claude Code only, not other AI tools.
- It covers the file tools, and shell commands Claude Code recognises, such as `cat`. A script that opens the file itself, or a search that never names it, can still reach it. Closing that gap needs an operating system sandbox.

## Acceptance checks
- [x] SA1: All 4 examples pass as automated tests, for the API and for the page.
- [x] SA2: In a copy of the repo with a synthetic data file, Claude Code is refused when it tries to read or change that file. An automated test checks that the rules stay in the settings.
