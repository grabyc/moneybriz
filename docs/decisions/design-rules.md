# Design rules: decisions and lessons

**Spec:** none, because nothing the app does changed | **Log:** `docs/log/design-rules.md` | **Written:** 2027-01-01

Same format as `docs/decisions/000-setup.md`, which explains the fields. The owner asked whether
to follow the SOLID design principles from now on. This records the answer and the cleanup that
came with it.

## Summary
| ID | Decision | Source | Importance |
|---|---|---|---|
| [A16](#a16) | Three concrete design rules, instead of "follow SOLID" | Owner, from options by Claude | High |
| [A17](#a17) | What the API sends back has its own file | Claude, approved by the owner | Medium |

## Architectural decisions

### A16
**Three concrete design rules, instead of "follow SOLID"**
- **What:** `CLAUDE.md` has three rules under "Architecture rules": each file has one job, rules receive what they need, and code is shared at the third repetition.
- **Why:** the code already followed most of SOLID. What was missing was a rule that a reviewer can check in a pull request.
- **Alternatives:** write "follow SOLID" in `CLAUDE.md`; change nothing.
- **Trade-off:** three rules cover less than five principles, and "one job" still needs judgment.
- **When to reconsider:** a third account type, such as investments, or the third form, which slice 2b may add.
- **AI SDLC importance: High.** A famous name is a vague instruction. An agent may answer it with extra classes and layers, which the owner then has to review.

How each principle applies here:

| Principle | In plain words | In MoneyBriz |
|---|---|---|
| Single responsibility | One reason to change | The first rule. It applies to Python files and React components |
| Open/closed | New cases without editing old code | Not a rule. With two account types, a few short checks are easier to read than one class per type |
| Liskov substitution | A subtype works wherever its parent does | Not a rule. There is almost no inheritance |
| Interface segregation | Ask only for what you need | Part of the second rule. Example: `Counted` in `movements.py` |
| Dependency inversion | Rules don't depend on details | The second rule. `test_architecture.py` checks the imports |

### A17
**What the API sends back has its own file**
- **What:** `views.py` holds the answers and the functions that fill them in. `app.py` keeps the requests and the errors. Two rules also left `app.py`: totals per currency went to `accounts.py`, and separating upcoming movements went to `movements.py`.
- **Why:** `app.py` had changed more often than any other backend file, and slice 2b would add more to it. Those two rules were in interface code, against `CLAUDE.md`, and no test could notice.
- **Alternatives:** do it as part of slice 2b, which mixes moved and new code in one review; also split the addresses into one file for accounts and one for movements, which isn't needed yet.
- **Trade-off:** one more file to know, and following a request now takes one more step.
- **AI SDLC importance: Medium.** A move is easy to review when it is alone and something proves that nothing changed. Here, the API description and the client came out identical, and no existing test was edited.
