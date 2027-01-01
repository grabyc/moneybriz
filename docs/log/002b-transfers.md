# Slice 2b: Transfers and card payments

**Spec:** specs/002b-transfers.md | **PR:** #19, and a second one for converting | **Result:** 4 of 4 acceptance checks pass

## Outcome
Money moved between two accounts is recorded once and seen in both. It can be edited, deleted and
reconciled from either one. A movement can be turned into a transfer, and back (second PR).

## Time
| Step | Hours |
|---|---|
| Interview, spec and plan review | 0.5 |
| Review, first PR | 1 |
| Review, second PR | 1 |
| Total | 2.5 |

## The loop
- **Spec:** two rounds of four questions, 7 decisions. One answer replaced a rule in the brief.
- **Build, first PR:** the tables moved to `database.py` first, without other changes. Then 53 backend
  and 13 page tests. All but one failed before the code existed. That one checks that editing a
  normal movement doesn't offer Transfer yet. One more backend test came after the code: nobody
  else can write between the check and the save.
- **Verify, first PR:** 303 pytest, 78 Vitest and 5 Playwright tests. Also broke 21 backend lines one
  at a time, and a test failed each time. Moved a made-up file between the previous version and the
  new one, twice. Looked at the page at 1.280 pixels. With 20.000 movements, half of them
  transfers, the account page takes 1,5 seconds.
- **Build, second PR:** 14 backend and 4 page tests first. Two page tests from the first PR
  said that converting wasn't offered: one was changed and the other replaced. All but one failed
  before the code existed. That one checks a deleted movement, which already got the right answer.
- **Verify, second PR:** 317 pytest, 81 Vitest and 6 Playwright tests. Also broke 11 backend lines
  one at a time, and a test failed each time.
- **Review:** nothing

## Problems found before merge
| Problem | How it was found | Response |
|---|---|---|
| The date help mentioned only one account's opening date, but both count | Looking at a picture of the form | It now mentions both |
| An expected balance in a new test was added up wrong | Checking the sum by hand before writing the code | Corrected |
| The results of one exercise in the guide were out of date | Repeating it in a copy | Corrected |
| A page test ended while the page was still loading, which could hide errors | A stray error in the test output | The test now waits |

## Defects found after merge
none

## Lessons
none

## Change for the next slice
none

## Open items
- If a transfer was recorded in both accounts before this slice, converting one leaves the other. The form warns about it, but the app doesn't look for the duplicate.
- An older version of the app shows transfers without a payee, and can delete only one half. Don't go back to one after recording transfers.
