# Spec 001b: Backup and restore

**Status:** v1, approved | **Date:** 2026-12-29

## Goal
The household can go back to an earlier copy of its data after a mistake or a damaged file.

## Non-goals
- Protection from a broken, lost or stolen computer: copies are on the same disk
- Copies while the app is running, encryption, or a restore screen in the app
- Restoring copies made before a change to the database structure. Slice 2 must decide this when it adds tables

## Backup
- When the app starts, before anything can change, it copies the data to `data/backups/`.
- It makes at most one copy per day, and none if nothing changed since the newest copy.
- It keeps the 5 newest daily copies, and deletes an old one only after the new one is complete.
- If the data file is damaged or the copy can't be made, the app doesn't start. The terminal says why and names the restore command. Existing copies aren't touched.

## Restore
- `./restore.sh` lists the copies, newest first, with their date and number of accounts, and asks for a number. Pressing only Enter cancels.
- It first saves the current data, even if damaged, so a restore can be undone. It keeps the 5 newest of these saves, apart from the daily copies, and lists them too.
- It refuses to run while the app is running.
- It ends by asking you to start the app and reload any open MoneyBriz page.

## Examples

| # | Situation | Expected result |
|---|---|---|
| 1 | First start ever, with no data file | The app starts; no copy |
| 2 | Data has Main bank, no copies; start on 29/12 | One copy, 29/12, with Main bank |
| 3 | After 2, add Visa and restart on 29/12 | Still one copy, without Visa |
| 4 | After 3, start on 30/12 | Second copy, 30/12, with both accounts |
| 5 | After 4, change nothing and start on 31/12 | No new copy |
| 6 | Copies from 25/12 to 29/12, data changed; start on 30/12 | Copies from 26/12 to 30/12 |
| 7 | After 4, restore 29/12 | The app has only Main bank |
| 8 | After 7, restore the data saved before the restore | Both accounts are back |
| 9 | Run restore and press only Enter | Nothing changes |
| 10 | The data file is damaged; start | The app doesn't start and explains; copies unchanged |
| 11 | The copy can't be written; start | The app doesn't start and explains; no half-made copy remains |

## Edge cases
- Restore with no copies: says so and changes nothing.
- An invalid number: asks again.
- A damaged copy: marked as damaged in the list, and can't be restored.
- Restore while the app is running: refused, and nothing changes.

## Acceptance checks
- [x] AC1: All 11 examples pass as automated tests.
- [x] AC2: Every edge case has an automated test.
- [x] AC3: Copies are excluded from git and covered by the rule that denies Claude Code access to `data/`.
- [x] AC4: `./restore.sh` works from start to finish on a made-up data file.

## Owner decisions (2026-12-29)

| # | Question | Decision |
|---|---|---|
| D1 | What should backups protect from? | Mistakes and damaged files only. Accepted trade-off: a broken, lost or stolen computer loses everything |
| D2 | When is a copy made? | When the app starts. An app left open for days makes no new copies |
| D3 | How many copies are kept? | One per day with changes, the last 5 |
| D4 | What if the copy can't be made? | The app doesn't start, and explains why |
| D5 | How is a copy restored? | With one command in the terminal, which saves the current data first |
| D6 | Are deleted accounts removed from the copies? | No. They stay until newer copies replace them |
