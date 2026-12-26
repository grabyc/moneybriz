# Slice 1: Create and list accounts

**Specs:** specs/000a-local-safety.md (PR #4, merged 2026-12-26) and specs/001-accounts.md | **PR:** #5, merged 2026-12-26 | **Result:** 7 of 7 acceptance checks pass

## Outcome
Accounts can be created in a dialog and are listed by currency. Amounts use the
accounting format, and debt is shown in red. Before that, a small safety slice
limited the app to local host names and denied Claude Code access to `data/`.

## Time
| Step | Hours |
|---|---|
| Interview, spec and plan review | 0.5 |
| Backend review | 1 |
| Frontend review | 1 |
| Total | 2.5 |

## The loop
- **Spec:** two rounds of questions, then two more found by comparing the spec with
  the brief. The spec went from 10 examples and 4 decisions to 16 and 14.
- **Plan:** approved as written.
- **Build:** backend first, then the page. Tests were written first, against empty
  stubs, so they failed on behaviour and not on missing files.
- **Verify:** 93 pytest, 12 Vitest and 1 Playwright test. Also checked from a fresh
  clone and by looking at the real page.
- **Review:** checked backend files; 

## Problems found before merge
| Problem | How it was found | Response |
|---|---|---|
| The list showed `150.000,50`, but the form rejected it | Comparing two answers in the interview | The form now accepts the accounting format |
| The spec did not say if a balance is from the start or end of the day | Comparing the spec with what slice 2 needs | Decided: end of the day |
| The restart test passed before the feature existed | Checking which new tests passed too early | Made it require a listed account |
| The page scrolled sideways in a narrow window | Looking at a screenshot | Fixed. Two attempts: the first guess at the cause was wrong |
| The date picker can show month before day | Looking at a screenshot | Accepted by the owner (D14) |
| Red depended on the word "owed" | Trying an exercise for the guide | Colour and wording are now separate |

## Defects found after merge
none

## Lessons
1. Comparing answers with each other finds conflicts that no single question shows.
2. Tests passed while the page was visibly wrong. Look at the real page every time.
3. Check which new tests pass before the code exists. They may test nothing.

## Change for the next slice
- Add minus sign to owed money
- Replace browser date picker with calendar component (date will depend on app config and not on system config)
- Reorganize guide into whole picture, ci, frontend, backend (one file per topic; files could be linked)
- add SOLID design principles to backend

## Open items
- Before real data: a spec for editing accounts, a backup, and a decision on the sandbox.
- The narrow window layout has no automated test.
