# Slice 2e: Reconciled movements

**Spec:** specs/002e-reconciled.md | **PR:** [to add] | **Result:** 4 of 4 acceptance checks pass

## Outcome
Each movement has a checkbox to mark it as checked against the bank's statement. While marked, its
direction, date and amount are locked. Older data files are updated when the app starts.

## Time
| Step | Hours |
|---|---|
| Interview, spec and plan review | 0.5 |
| Review | 0.5 |
| Total | 1 |

## The loop
- **Spec:** one round of four questions, 4 decisions. Spec and plan approved together.
- **Build:** 17 backend tests and 6 page tests first. All but one failed before the code existed.
  That one compares an updated file with a new one, so it had nothing to compare yet.
- **Verify:** 246 pytest, 65 Vitest and 4 Playwright tests. Also broke 10 backend lines one at a
  time, and a test failed each time. Opened a made-up file from the previous version with the new
  one, with the old one again, and back. Looked at the page at 1.280 and 1.040 pixels.
- **Review:** none

## Problems found before merge
| Problem | How it was found | Response |
|---|---|---|
| In a long list, the "could not save" message would be out of view | Looking at a picture of the page | It now stays in view, with a browser test |
| The first browser test for that message depended on timing, and passed even without the fix | Removing the fix to see the test fail | A new test with a long list. The checkbox also says when it is saving, so tests can wait |
| The locked form still said that any detail can change | Looking at a picture of the page | Its text now names what can change |

## Defects found after merge
none

## Lessons
none

## Change for the next slice
none

## Open items
- If today's copy already exists, no new one is made just before the update (accepted, D4).
