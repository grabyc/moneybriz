# Slice 2c: Total per currency

**Spec:** specs/002c-totals.md | **PR:** [to add] | **Result:** 4 of 4 acceptance checks pass

## Outcome
The account list ends each currency's table with a total: savings minus what is owed on cards.

## Time
| Step | Hours |
|---|---|
| Interview, spec and plan review | [owner] |
| Review | [owner] |
| Total | [owner] |

## The loop
- **Spec:** one round of three questions, 3 decisions. Spec and plan approved together.
- **Build:** 12 backend and 2 page tests first. All failed before the code existed.
- **Verify:** 220 pytest, 58 Vitest and 3 Playwright tests. Also broke 6 backend lines one at
  a time, and a test failed each time. Looked at the page in a normal and a narrow window with
  the largest amounts. With 20.000 made-up movements the list takes 0,4 seconds.
- **Review:** [owner]

## Problems found before merge
| Problem | How it was found | Response |
|---|---|---|
| The results of two exercises in the guide were out of date | Repeating them in a copy | Corrected |

## Defects found after merge
[owner]

## Lessons
[owner]

## Change for the next slice
[owner]

## Open items
- In a narrow window, balances and totals are cut off until the table is scrolled sideways.
