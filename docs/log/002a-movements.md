# Slice 2a: Income and spending

**Spec:** specs/002a-movements.md | **PRs:** backend #13, merged 2026-12-31; page #14, merged 2026-12-31 | **Result:** 5 of 5 acceptance checks pass

## Outcome
Income and spending can be recorded, edited and deleted. Each account has its own page with
its current balance, what is upcoming, and its movements. The list shows current balances.

## Time
| Step | Hours |
|---|---|
| Interview, spec and plan review | 1 |
| Backend review | 1 |
| Page review | 1 |
| Total | 3 |

**Timing week, to compare after slice 4:** 30 minutes

## The loop
- **Spec:** four rounds of questions, 13 decisions.
- **Plan:** approved as written, with two pull requests.
- **Build, part 1:** 51 movement tests first. All failed before the code existed.
- **Verify, part 1:** 208 pytest, 30 Vitest and 2 Playwright tests. Also opened made-up data
  created by the previous version, restored an old copy and undid the restore.
- **Build, part 2:** the page tests first, 27 of them failing before the page existed.
- **Verify, part 2:** 208 pytest, 56 Vitest and 3 Playwright tests. Also looked at the page
  in a normal and a narrow window.
- **Review:** nothing

## Problems found before merge
| Problem | How it was found | Response |
|---|---|---|
| The agent said existing accounts would have to be typed again | Trying it with made-up data before writing the spec | Corrected. A new table leaves the old data as it is |
| A draft test checked the SQL text instead of the behaviour | Reading the test again before running it | It now tries to write from a second connection |
| In a narrow window, the hint in the category field was cut off, and the balance was too far to the right | Looking at pictures of the page | Shorter hint, narrower table |
| An account opened today refuses a movement dated today, without saying why | Reading the rules again after part 1 | The form now explains that the opening balance includes that day |

## Defects found after merge
none

## Lessons
1. none

## Change for the next slice
- Add and rename categories in the app; screen and rules for renaming and removing categories already in use
- Accounts with movements can be deactivated and archived; listed as deactivated and/or archived accounts (greyed out); don't affect total balance
- In account's movements list, upcoming movements affect account balance; a line should show current's date balance to differentiate upcoming movements from old movements


## Open items
- The list of backup copies still says only how many accounts each one has.
- A change to an existing table still needs its own decision about old data. Done in slice 2e.
