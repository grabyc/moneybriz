# Slice 2e decisions and lessons

**Spec:** `specs/002e-reconciled.md` | **Log:** `docs/log/002e-reconciled.md` | **Written:** 2026-12-31

Same format as `docs/decisions/000-setup.md`, which explains the fields. The spec's own
decision table (D1 to D4) records what was decided. This file adds the reasons and
alternatives for the ones worth reusing.

## Summary
| ID | Decision | Source | Importance |
|---|---|---|---|
| [A15](#a15) | The app updates an older data file when it starts | Owner | High |
| [F12](#f12) | What the bank confirmed is locked until unticked | Owner | High |
| [T14](#t14) | Test the update with a file from the real previous version | Claude (build) | High |

## Architectural decisions

### A15
**The app updates an older data file when it starts**
- **What:** a short check adds the `reconciled` column if the file doesn't have it.
- **Why:** nobody has to run anything, and restored older copies work too.
- **Alternatives:** a separate table for the marks, which leaves the old one untouched but splits one thing in two; a migration package such as Alembic, which is more than one column needs.
- **Trade-off:** the check fits only simple changes. If a later one converts data, a numbered list of updates would be safer. The update also doesn't make its own copy: it relies on the daily one.
- **AI SDLC importance: High.** This is the first change to a table with real data. Ask what happens to old files, old copies and a crash halfway, before the code is written.

## Functional decisions

### F12
**What the bank confirmed is locked until unticked**
- **What:** direction, date, amount and deletion are refused while a movement is reconciled. Payee, category and note aren't, because the bank doesn't confirm them.
- **Why:** otherwise a movement could stop matching the bank while still marked as checked.
- **Alternatives:** editing removes the mark; the mark has no effect.
- **AI SDLC importance: High.** The request described a flag, not what it protects. That question changed most of the backend work.

## Testability and maintainability decisions

### T14
**Test the update with a file from the real previous version**
- **What:** the tests hold the exact old table definitions. By hand, a file was also created with the merged version, opened with the new one, then with the old one, and again with the new one.
- **Why:** a file made up from memory can differ from the real ones. Going back to the old version also works, because the column has a default value in the database.
- **Alternatives:** test only with files that the new version creates, which would never run the update.
- **AI SDLC importance: High.** An agent's tests start with empty data unless asked. Real data never does.
