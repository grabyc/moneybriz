# Design rules and a smaller app.py

**Spec:** none, because nothing the app does changed | **PR:** (number) | **Result:** same behaviour, all checks pass

## Outcome
`CLAUDE.md` has three design rules, taken from SOLID. `app.py` went from 422 to 251 lines: what the
API sends back is now in `views.py`, and two rules moved to the rule files.

## Time
| Step | Hours |
|---|---|
| Evaluation and plan review | 0.5 |
| Review | 0.5 |
| Total | 1 |

## The loop
- **Plan:** an evaluation of SOLID against the code, with three options. The owner chose the rules
  and the cleanup before slice 2b.
- **Build:** 3 backend tests first. All failed before the code existed.
- **Verify:** 249 pytest, 65 Vitest and 4 Playwright tests. The API description and the client came
  out identical, and no existing test was edited. The old and new versions gave the same answers on
  12 made-up data files. Also broke 8 backend lines one at a time: 7 made a test fail at first, and
  all 8 after the fix below.
- **Review:** read design principles analysis

## Problems found before merge
| Problem | How it was found | Response |
|---|---|---|
| Two rules were in `app.py`, although `CLAUDE.md` keeps calculations out of interface code | Evaluating SOLID | Moved, each with its own test |
| The new test for totals didn't notice currencies in the wrong order | Breaking that line on purpose | The test now checks the order too |

## Defects found after merge
none

## Lessons
analysis of SOLID principles in this app, and rationale behind application of those principles

## Change for the next slice
none

## Open items
- The two forms in the page repeat their saving and error code. If slice 2b adds a third form, share it then.
- `test_architecture.py` checks what each file imports. It can't notice a rule written in `app.py` or `views.py`, so that stays a review question.
