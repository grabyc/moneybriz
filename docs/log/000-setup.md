# Slice 0: Project setup

**Spec:** specs/000-setup.md | **PR:** #1, merged 2026-12-25 | **Result:** 6 of 6 acceptance checks pass

## Outcome
`./start.sh` builds and starts the app on 127.0.0.1. The page shows text from
the API. CI runs five jobs on every PR, and `main` only accepts PRs that pass them.

## Time
| Step | Hours |
|---|---|
| Spec and plan review | [you] |
| Backend and CI review | [you] |
| Frontend review | [you] |
| Total | [you] |

## Size
50 files changed. About 470 lines are hand-written code, tests, config and
scripts. Most of the rest is lock files and generated code.

## The loop
- **Spec:** did not say what text to show, or whether to install unused stack
  packages. Both were settled in the plan.
- **Plan:** the owner edited the plan file directly: Node 26, and Tailwind and
  shadcn/ui included now. SQLModel waits for slice 1.
- **Build:** tests were written first and shown failing, then the code.
- **Verify:** 4 pytest, 3 Vitest and 1 Playwright test. Also checked from a fresh clone.
- **Review:** [you: what you read, what you questioned, what was hard to follow]

## Problems found before merge
| Problem | Cause | Response |
|---|---|---|
| CLAUDE.md line 24 made no sense | Editing mistake | Owner corrected it |
| Client generator crashed | No support for TypeScript 7 | Pinned TypeScript 6 |
| A shadcn/ui file would have been left out of git | `.gitignore` ignored every `lib/` | Added an exception |
| Claude said AC4 was proven when it was not | The job failed at lint, so the test never ran | Reran with a real test failure and corrected the PR |

## Defects found after merge
None known as of 2026-12-25.

## Lessons
1. A red CI job is not proof until the cause of the failure is checked.
2. Editing the plan file directly worked well for giving decisions.
3. [you]

## Change for the next slice
- [you: for example, state exact page text in the spec]

## Open items
- npm audit: 6 issues in the client generator, a development-only tool.
