# Slice 1a: Edit and delete accounts

**Spec:** specs/001a-edit-accounts.md | **PR:** #10, merged 2026-12-29 | **Result:** 4 of 4 acceptance checks pass

## Outcome
Any detail of an account can be corrected, and an account can be deleted after confirming.

## Time
| Step | Hours |
|---|---|
| Interview, spec and plan review | 0.5 |
| Backend review | 1 |
| Frontend review | 1 |
| Total | 2.5 |

## The loop
- **Spec:** two rounds of questions, seven in total. The second round came from working
  through the answers of the first.
- **Plan:** approved as written. During the build, the edit dialog got its own component,
  `EditAccount.tsx`, instead of living in `App.tsx`.
- **Build:** tests first, then the backend, then the page.
- **Verify:** 126 pytest, 30 Vitest and 2 Playwright tests. Also checked by looking at the
  real page in a normal and a narrow window.
- **Review:** [you: what you read, what you questioned, what was hard to follow]

## Problems found before merge
| Problem | How it was found | Response |
|---|---|---|
| A new account could get a deleted account's number | Asking what an old browser tab could do | Numbers are never reused |
| After a deletion, the keyboard focus was lost | Playwright | The page waits until the dialog has closed |
| The Edit column squeezed nicknames in a narrow window | Looking at a screenshot | The table is wider and scrolls |
| A long nickname pushed the delete buttons off the screen | Looking at a screenshot | The nickname wraps |

## Defects from earlier slices
| Defect | Since | Cause | Response |
|---|---|---|---|
| If the app crashed while saving, the form showed no message | Slice 1 | Only answers in the expected format were tested | Fixed, with a test |

## Defects found after merge
[to add]

## Lessons
1. Work through the answers to one round of questions before writing. They raise the next ones.
2. Test with the longest allowed text, not only typical examples.

## Change for the next slice
- Nothing in mind

## Open items
- After the merge, the owner deletes `data/moneybriz.db`, which has only made-up accounts.
- Before real data: a backup, and a decision on the sandbox.
- Slice 2 must decide what can change or be deleted once an account has movements.
