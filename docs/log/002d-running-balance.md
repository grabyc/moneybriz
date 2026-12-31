# Slice 2d: Balance after each movement

**Spec:** specs/002d-running-balance.md | **PR:** [to add] | **Result:** 4 of 4 acceptance checks pass

## Outcome
The account page shows the balance after each movement. For upcoming ones, it is the expected balance.

## Time
| Step | Hours |
|---|---|
| Interview, spec and plan review | 0.5 |
| Review | 0.5 |
| Total | 1 |

## The loop
- **Spec:** one question, 1 decision. Spec and plan approved together.
- **Build:** 9 backend tests and 1 page test first, plus one page test updated for the new
  column. All failed before the code existed.
- **Verify:** 229 pytest, 59 Vitest and 3 Playwright tests. Also broke 7 backend lines one at
  a time, and a test failed each time. Looked at the page in a normal and a narrow window with
  the longest values. With 20.000 made-up movements in one account, the answer takes 0,9
  seconds; before, 0,7.
- **Review:** none

## Problems found before merge
| Problem | How it was found | Response |
|---|---|---|
| With a new column, the payee column would be too narrow | Adding up the column widths while planning | Both pages are wider: 850 pixels instead of 720 |

## Defects found after merge
none

## Lessons
devices for built version should be defined as early as possible

## Change for the next slice
none

## Open items
- None. At phone width the tables need sideways scrolling, which is accepted: the owner defined
  version 1 as a desktop version (2026-12-31).
