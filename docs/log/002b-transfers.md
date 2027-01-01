# Slice 2b: Transfers and card payments

**Spec:** specs/002b-transfers.md | **PR:** (number), and a second one for converting | **Result:** (pending the second PR)

## Outcome
First PR: money moved between two accounts is recorded once and seen in both. It can be edited,
deleted and reconciled from either one. Turning a movement into a transfer, and back, comes in the
second PR.

## Time
| Step | Hours |
|---|---|
| Interview, spec and plan review | [owner] |
| Review, first PR | [owner] |
| Review, second PR | [owner] |
| Total | [owner] |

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
- **Review:** [owner]

## Problems found before merge
| Problem | How it was found | Response |
|---|---|---|
| The date help mentioned only one account's opening date, but both count | Looking at a picture of the form | It now mentions both |
| The results of one exercise in the guide were out of date | Repeating it in a copy | Corrected |
| A page test ended while the page was still loading, which could hide errors | A stray error in the test output | The test now waits |

## Defects found after merge
[owner]

## Lessons
[owner]

## Change for the next slice
[owner]

## Open items
- Until the second PR, a card payment recorded earlier as "Not spending" has to be deleted and added again as a transfer.
- An older version of the app shows transfers without a payee, and can delete only one half. Don't go back to one after recording transfers.
