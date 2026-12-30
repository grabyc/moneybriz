# Slice 1b: Backup and restore

**Spec:** specs/001b-backup.md | **PR:** #11, merged 2026-12-29 | **Result:** 4 of 4 acceptance checks pass

## Outcome
The app copies its data once per day with changes, and keeps the last 5 copies. One
command goes back to a copy. A damaged data file stops the app with an explanation.

## Time
| Step | Hours |
|---|---|
| Interview, spec and plan review | 0.5 |
| Backend review | 0.5 |
| Total | 1 |

## The loop
- **Spec:** two rounds of questions, six in total. The second round came from two answers
  that did not work together.
- **Plan:** approved as written.
- **Build:** tests first, against empty stubs, then the backup, then the restore.
- **Verify:** 154 pytest, 30 Vitest and 2 Playwright tests. Also tried the whole flow by
  hand with made-up data.
- **Review:** [you: what you read, what you questioned, what was hard to follow]

## Problems found before merge
| Problem | How it was found | Response |
|---|---|---|
| Five restarts in a day would push out every older copy | Comparing two answers in the interview | One copy per day |
| SQLite accepts an empty file as valid | A small experiment while planning | A file without the accounts table counts as damaged |
| Two new tests passed before the code existed | Checking which tests passed too early | They now check that the question was asked |
| The list said a copy was from before that day's changes, but it included some | Trying the flow by hand | It now shows the time the copy was made |
| "Your previous data was saved" appeared when there was none | Reading the code again | Fixed, with a test |

## Defects found after merge
None

## Lessons
1. A clear message can still be wrong. Check it against what really happened.

## Change for the next slice
- nothing in mind

## Open items
- Sandbox: decided on 2026-12-30 not to add one.
- Accepted: a broken, lost or stolen computer loses everything.
- Slice 2 must decide what happens to older copies when the database structure changes.
