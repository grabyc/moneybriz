# Slice 2c decisions and lessons

**Spec:** `specs/002c-totals.md` | **Log:** `docs/log/002c-totals.md` | **Written:** 2026-12-31

Same format as `docs/decisions/000-setup.md`, which explains the fields. The spec's own
decision table (D1 to D3) records what was decided. This file adds the reasons and
alternatives for the ones worth reusing.

## Summary
| ID | Decision | Source | Importance |
|---|---|---|---|
| [A14](#a14) | The list and its totals travel in one answer | Claude, approved by the owner | Medium |
| [F10](#f10) | One net total per currency | Owner | Medium |

## Architectural decisions

### A14
**The list and its totals travel in one answer**
- **What:** `GET /api/accounts` returns the accounts and the totals. Before, it returned only the accounts.
- **Why:** with two requests, a change in between could show a total that doesn't match its list.
- **Alternatives:** a second request for the totals; adding them up in the page, which breaks the rule that money is calculated in the backend.
- **Trade-off:** the shape of an existing answer changed, so the helpers that read it in seven test files changed too. What those tests check stayed the same.
- **AI SDLC importance: Medium.** When an agent edits existing tests, check that only the way of reading changed, not what is expected.

## Functional decisions

### F10
**One net total per currency**
- **What:** savings minus what is owed on cards.
- **Why:** it answers "how much is really ours?", and it equals the sum of the column above it.
- **Alternatives:** separate totals for savings and cards; both, plus the net one.
- **Trade-off:** upcoming movements aren't included, so money already promised still looks available.
- **AI SDLC importance: Medium.** "Total balance" had several meanings. One question before the spec settled it.
