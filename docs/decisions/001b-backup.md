# Slice 1b decisions and lessons

**Spec:** `specs/001b-backup.md` | **Log:** `docs/log/001b-backup.md` | **Written:** 2026-12-29

Same format as `docs/decisions/000-setup.md`, which explains the fields. The spec's own
decision table (D1 to D6) records what was decided. This file adds the reasons and
alternatives for the ones worth reusing.

## Summary
| ID | Decision | Source | Importance |
|---|---|---|---|
| [F8](#f8) | One copy per day with changes, the last 5 | Owner | Medium |
| [S9](#s9) | Copies stay on the same disk | Owner | High |
| [S10](#s10) | Without a backup, the app does not start | Owner | High |
| [S11](#s11) | A restore can be undone | Claude | High |
| [A9](#a9) | A lock on the data, not a check of the port | Claude | Medium |
| [T10](#t10) | Try the whole flow by hand | Claude (build) | High |

## Functional decisions

### F8
**One copy per day with changes, the last 5**
- **What:** the first start of a day copies the data, if it changed since the newest copy.
- **Why:** with one copy per start, five restarts in a day would push out everything older.
- **Alternatives:** the last 5 starts; both kinds; keep every copy.
- **Trade-off:** a mistake noticed after more than 5 days of use may be in every copy.
- **AI SDLC importance: Medium.** Two answers that were fine alone ("on each start" and "keep 5") did not work together. The agent asked again before writing the spec.

## Security decisions

### S9
**Copies stay on the same disk**
- **What:** copies protect from mistakes and damaged files only.
- **Why:** the simplest option, and the copies stay inside `data/`, which git ignores and Claude Code may not read.
- **Alternatives:** a second folder on a USB drive or a synced folder.
- **Trade-off:** a broken, lost or stolen computer loses everything.
- **AI SDLC importance: High.** The word "backup" can hide this gap. The spec lists what it does **not** protect from.

### S10
**Without a backup, the app does not start**
- **What:** a damaged file or a failed copy stops the start, with a message that names the restore command.
- **Why:** a warning in the terminal is easy to miss, because the user looks at the browser.
- **Alternatives:** start with a warning in the terminal or on the page.
- **AI SDLC importance: High.** A backup that fails silently is worse than none, because people rely on it.

### S11
**A restore can be undone**
- **What:** the current data is saved before it is replaced, even when it is damaged.
- **Why:** choosing the wrong copy would otherwise lose the latest work.
- **Alternatives:** only ask "are you sure?".
- **AI SDLC importance: High.** Undo protects better than a question, which people answer without reading.

## Architectural decisions

### A9
**A lock on the data, not a check of the port**
- **What:** the running app holds a lock on a file in `data/`. The restore command and a second start both respect it.
- **Why:** the system releases the lock even after a crash, and another program on port 8000 does not matter.
- **Alternatives:** check port 8000; write a file with the process number.
- **Trade-off:** works on Linux and macOS, not on Windows.
- **AI SDLC importance: Medium.** Check the thing you want to protect, not a sign of it.

## Testability and maintainability decisions

### T10
**Try the whole flow by hand**
- **What:** back up, damage the file, see the app refuse, restore, and start again, with made-up data.
- **Why:** all the tests passed while a label said "before that day's changes" for a copy that included them.
- **Alternatives:** trust the tests.
- **AI SDLC importance: High.** The tests checked the label the agent wrote, not whether it was true.

## New reusable rules
1. For a backup, write down what it does not protect from. ([S9](#s9))
2. Test the restore, not only the backup. A copy nobody has restored is a guess.
3. Compare the owner's answers with each other before writing the spec. ([F8](#f8))
4. A message to the user is a claim. Check that it is true in every case. ([T10](#t10))
