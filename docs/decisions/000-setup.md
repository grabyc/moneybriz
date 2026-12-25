# Slice 0 decisions and lessons

**Spec:** `specs/000-setup.md` | **PR:** #1 | **Log:** `docs/log/000-setup.md` | **Written:** 2026-12-25

What was decided while building the project skeleton, why, and what is worth reusing.
The log records what happened. This file records why.

## How to use this file
- **Starting a similar project:** read [Reusable rules](#reusable-rules) and the [checklist](#setup-checklist).
- **Writing a skill or CLAUDE.md:** copy the rules. Each one links to the decision it came from.
- **Changing something here:** read that decision's rationale and alternatives first.

**Fields**
- **Source:** who made the decision. *Owner*: chosen by the owner, or set in the brief, spec or CLAUDE.md. *Claude*: proposed in the plan and approved with it. *Claude (build)*: made during implementation, then reviewed in the PR.
- **Alternatives:** realistic options. Most were not tested, so treat them as starting points, not as rejected after a trial.
- **AI SDLC importance:** how much the decision matters when an AI agent writes the code. *High*: skipping it risks wrong or unsafe work going unnoticed. *Medium*: saves rework or review time. *Low*: mostly preference.

## Summary
| ID | Decision | Source | Importance |
|---|---|---|---|
| [F1](#f1) | Start with a skeleton that has no product features | Owner | High |
| [F2](#f2) | State the exact text the page shows | Claude | Medium |
| [F3](#f3) | One command starts everything | Owner | High |
| [D1](#d1) | Include Tailwind and shadcn/ui from the start | Owner | Medium |
| [D2](#d2) | Default theme and one component only | Claude | Low |
| [D3](#d3) | Design the loading and error states too | Claude | Medium |
| [A1](#a1) | Validation and calculations live in the backend | Owner | High |
| [A2](#a2) | Generate the API client from the schema | Owner | High |
| [A3](#a3) | FastAPI serves the built frontend | Owner | Medium |
| [A4](#a4) | Build the app through a function with inputs | Claude | Medium |
| [A5](#a5) | Leave out SQLModel until a table exists | Claude | Medium |
| [S1](#s1) | Listen on 127.0.0.1 only, and test it | Owner | High |
| [S2](#s2) | Synthetic data only; real data outside git | Owner | High |
| [S3](#s3) | Scan the whole git history for secrets | Owner | High |
| [S4](#s4) | Pin CI tools to exact, verified versions | Claude | Medium |
| [S5](#s5) | Assess audit warnings before acting on them | Claude (build) | Medium |
| [C1](#c1) | A GitHub rule blocks failing merges, with no bypass | Owner | High |
| [C2](#c2) | Prove the block with a deliberate failure | Claude | High |
| [C3](#c3) | Fail CI when the generated client is stale | Owner | High |
| [C4](#c4) | Five separate jobs, running in parallel | Claude | Medium |
| [C5](#c5) | CI and local use share the same scripts | Claude (build) | Medium |
| [T1](#t1) | Write tests first and show them failing | Owner | High |
| [T2](#t2) | The end-to-end test uses the real start command | Claude | High |
| [T3](#t3) | Fake the API in page tests, use the real one end to end | Claude | Medium |
| [T4](#t4) | Lock files and pinned tool versions | Owner | High |
| [T5](#t5) | Use TypeScript 6 until the generator supports 7 | Claude (build) | Low |
| [O1](#o1) | Approve a written plan before any change | Owner | High |
| [O2](#o2) | List every dependency with its reason | Owner | High |
| [O3](#o3) | Ask separately before public or lasting actions | Claude | High |
| [O4](#o4) | Keep a log and decision notes per slice | Owner | Medium |
| [O5](#o5) | Explain new patterns while the owner is learning | Owner | Medium |

## Functional decisions

### F1
**Start with a skeleton that has no product features**
- **What:** slice 0 is one page showing one text from the API. No accounts, no database.
- **Why:** it proves that every layer connects before any business logic exists. A failure can only come from the setup.
- **Alternatives:** start with accounts and add CI later; use a ready-made full-stack template.
- **AI SDLC importance: High.** An agent produces code quickly, so the checks must exist before the volume does.

### F2
**State the exact text the page shows**
- **What:** the spec gave no text. The plan proposed `MoneyBriz API is running` and the owner approved it.
- **Why:** a test needs an exact expected value.
- **Alternatives:** write the text in the spec; let the agent choose without saying so.
- **AI SDLC importance: Medium.** Agents fill gaps with plausible guesses. Naming the gap in the plan makes the guess visible.

### F3
**One command starts everything**
- **What:** `./start.sh` checks Node and uv, installs what changed, builds the page and starts the app.
- **Why:** household members should not need to know the tools. A wrong Node version gives a clear message instead of a confusing failure.
- **Alternatives:** separate documented steps; Docker; a desktop package.
- **AI SDLC importance: High.** People, tests and agents all start the app the same way, so "it runs" means one thing.

## Design and UX/UI decisions

### D1
**Include Tailwind and shadcn/ui from the start**
- **What:** Claude's first plan left them for slice 1. The owner moved them into slice 0.
- **Why:** the original reason was not recorded. The effect is that styling problems surfaced now, such as the `.gitignore` rule that would have hidden a shadcn/ui file.
- **Alternatives:** add them with the first real form; use plain CSS; use a packaged component library.
- **AI SDLC importance: Medium.** shadcn/ui copies components into the repo, so an agent can read and change them. The cost is more code to own.

### D2
**Default theme and one component only**
- **What:** the neutral theme and a single Card. The optional icon and variant packages were left out.
- **Why:** the spec rules out styling beyond the default.
- **Alternatives:** design a theme now; install the full component set.
- **AI SDLC importance: Low.** It mainly limits scope and the amount to review.

### D3
**Design the loading and error states too**
- **What:** the page shows `Loading…`, then the text, or `Could not reach the MoneyBriz API.` The error is marked as an alert, so screen readers announce it.
- **Why:** a blank page does not tell the user whether to wait or act.
- **Alternatives:** show only the success case; add a data-fetching library.
- **AI SDLC importance: Medium.** Specs often describe only success. Asking for all three states should be a standing rule.

## Architectural decisions

### A1
**Validation and calculations live in the backend**
- **What:** the frontend shows results and sends what the user typed.
- **Why:** money rules exist once, in Python, the language the owner reviews best.
- **Alternatives:** repeat validation in the frontend for faster feedback; put all logic in the frontend.
- **AI SDLC importance: High.** Place critical logic where the human reviewer is strongest.

### A2
**Generate the API client from the schema**
- **What:** FastAPI describes the API, and `@hey-api/openapi-ts` writes the TypeScript client. The result is committed and never edited by hand.
- **Why:** if an API field is renamed and the client regenerated, the frontend build fails instead of the page breaking later.
- **Alternatives:** handwritten `fetch` calls; `openapi-typescript` with `openapi-fetch`; generate at build time without committing.
- **AI SDLC importance: High.** It stops an agent from inventing endpoints or fields that do not exist.

### A3
**FastAPI serves the built frontend**
- **What:** one process and one address for both the page and the API.
- **Why:** simple to run, and no cross-origin settings are needed.
- **Alternatives:** separate frontend and backend servers; a proxy such as nginx.
- **Trade-off:** there is no live-reload setup yet, so page changes need a rebuild.
- **AI SDLC importance: Medium.** Fewer moving parts leave fewer places for an agent to misconfigure.

### A4
**Build the app through a function with inputs**
- **What:** `create_app(dist_dir)` returns the app. Tests pass a temporary folder; the real start passes the built page.
- **Why:** backend tests run without building the frontend.
- **Alternatives:** one global app object; environment variables.
- **AI SDLC importance: Medium.** Fast, isolated tests let an agent check its work often.

### A5
**Leave out SQLModel until a table exists**
- **What:** the database library waits for slice 1, although it is in the approved stack.
- **Why:** nothing in this slice would use or test it.
- **Alternatives:** install it now so slice 1 starts faster.
- **AI SDLC importance: Medium.** An approved stack is permission to use a tool, not a reason to install it early.

## Security decisions

### S1
**Listen on 127.0.0.1 only, and test it**
- **What:** the address is fixed in code, with no setting to change it. `test_main.py` checks it.
- **Why:** the app has no login, so other devices must not reach it.
- **Alternatives:** a configurable address; a login; a firewall rule.
- **AI SDLC importance: High.** `0.0.0.0` is common in examples, so an agent could introduce it by habit. A test catches that; a written rule alone does not.

### S2
**Synthetic data only; real data outside git**
- **What:** real data stays in `data/`, which git ignores and agents must not open.
- **Why:** the repo is public, and prompts leave the computer.
- **Alternatives:** a private repo; anonymised real data; encrypted files in git.
- **AI SDLC importance: High.** An agent reads whatever it can reach. Today this is an instruction, not a technical block (see [Known gaps](#known-gaps)).

### S3
**Scan the whole git history for secrets**
- **What:** gitleaks runs on every PR and checks every commit, not only the latest.
- **Why:** a secret that was committed and later deleted is still public.
- **Alternatives:** GitHub's own secret scanning; a check before each commit; both.
- **AI SDLC importance: High.** Agents create many files quickly, and a person may not read every line.

### S4
**Pin CI tools to exact, verified versions**
- **What:** GitHub Actions are pinned to commit hashes. The gitleaks download is checked against its checksum. The workflow only has read access.
- **Why:** a version tag can be moved to different code. A hash cannot.
- **Alternatives:** version tags; automatic updates through Dependabot or Renovate.
- **AI SDLC importance: Medium.** Look up current versions and hashes; an agent's memory of them may be outdated.

### S5
**Assess audit warnings before acting on them**
- **What:** `npm audit` reported 6 issues, 3 of them critical, all from the client generator. The generator was kept.
- **Why:** it is a development-only tool that reads our own schema, and the issues need Windows or hostile input. Shipped packages had none. The suggested fix was a downgrade.
- **Alternatives:** downgrade; force newer versions of the affected packages; change generator.
- **AI SDLC importance: Medium.** An agent should neither ignore a warning nor run `audit fix --force`. It should report who is affected and how.

## CI/CD decisions

### C1
**A GitHub rule blocks failing merges, with no bypass**
- **What:** `main` requires a PR and all five jobs. This applies to the owner too. No approving review is required, because a sole owner cannot approve their own PR.
- **Why:** without the rule, CI only gives advice.
- **Alternatives:** let admins bypass it; require a review once a second person joins; also require branches to be up to date.
- **AI SDLC importance: High.** The limit is enforced by the platform, so it does not depend on an agent following instructions.

### C2
**Prove the block with a deliberate failure**
- **What:** a temporary PR contained a failing test. GitHub reported it as `BLOCKED`, while the real PR stayed `CLEAN`.
- **What went wrong:** in the first attempt the job failed at lint, so the test never ran. Claude had already reported success, then found the real cause in the log and repeated the check.
- **Why:** a protection that has never been triggered is only assumed to work.
- **Alternatives:** trust the settings page; test in a separate repo.
- **AI SDLC importance: High.** An agent can report the expected result for the wrong reason. Always ask for the cause as well as the status.

### C3
**Fail CI when the generated client is stale**
- **What:** CI regenerates the client and fails if any file changes or appears.
- **Why:** committed generated code can quietly fall behind the API.
- **Alternatives:** do not commit it; regenerate automatically before each commit.
- **AI SDLC importance: High.** It also catches hand edits to generated code, which an agent might make as a quick fix.

### C4
**Five separate jobs, running in parallel**
- **What:** `backend`, `frontend`, `client`, `e2e` and `secrets`. On PR #1 the slowest took 50 seconds.
- **Why:** the job name shows which area failed, and total time is close to the slowest job.
- **Alternatives:** one job with all steps; run only the jobs affected by a change.
- **Trade-off:** steps inside a job still stop at the first failure, which is what hid the test in C2.
- **AI SDLC importance: Medium.** Fast, specific feedback gives an agent a clear next step.

### C5
**CI and local use share the same scripts**
- **What:** the stale-client check is `scripts/check-client.sh`, not commands written only in the CI file.
- **Why:** a CI failure can be reproduced on the computer.
- **Alternatives:** keep the logic in the workflow file; use a task runner such as `just` or `make`.
- **AI SDLC importance: Medium.** An agent can verify its work before pushing.

## Testability and maintainability decisions

### T1
**Write tests first and show them failing**
- **What:** all three test suites were run before the app code existed.
- **Why:** a test that has never failed may not test anything.
- **Alternatives:** write tests after the code; rely on manual checks.
- **AI SDLC importance: High.** Tests written after the code tend to confirm what the agent built, not what the spec asked for.
- **Limit:** these failures came from missing files. In later slices, also check that each test fails for the right reason.

### T2
**The end-to-end test uses the real start command**
- **What:** Playwright runs `./start.sh`, then compares the page with the real API response.
- **Why:** one test covers the start command, the build, the client and the page.
- **Alternatives:** start a separate test server; test against the development server.
- **AI SDLC importance: High.** The documented command cannot break without a failing test.

### T3
**Fake the API in page tests, use the real one end to end**
- **What:** Vitest replaces the client to test loading, success and error. Playwright uses the real API.
- **Why:** failures and delays are easy to simulate with a fake; only the real API proves the parts connect.
- **Alternatives:** simulate at network level with a tool such as MSW; only use end-to-end tests.
- **AI SDLC importance: Medium.** Fakes can hide a wrong assumption, so each faked boundary needs at least one real test.

### T4
**Lock files and pinned tool versions**
- **What:** both lock files are committed. `.nvmrc` and `.python-version` set the language versions, and CI reads the same Node version.
- **Why:** the same code gives the same result on every computer.
- **Alternatives:** version ranges only; a container image.
- **AI SDLC importance: High.** The computer had Node 18 while the tools needed 22 or newer. Check the real environment before planning.

### T5
**Use TypeScript 6 until the generator supports 7**
- **What:** the client generator crashed on TypeScript 7, although its declared requirements allowed it.
- **Why:** the plan already named this risk and its fallback, so work continued without a new decision.
- **Alternatives:** another generator; wait for support.
- **AI SDLC importance: Low** as a version choice. The method matters more: try a risky tool on a tiny example, and put the fallback in the plan.

## Other decisions

### O1
**Approve a written plan before any change**
- **What:** the plan listed files, dependencies and how each check would be verified. The owner edited it directly before approving.
- **Why:** correcting a plan costs minutes. Correcting finished code costs much more.
- **Alternatives:** let the agent start at once and review the result; answer questions in chat.
- **AI SDLC importance: High.** This is the main point where a person steers the work. Editing the file worked better here than answering a set of questions.

### O2
**List every dependency with its reason**
- **What:** each package had a one-line purpose, with a mark on those outside the approved stack.
- **Why:** each package adds updates, security exposure and things to learn.
- **Alternatives:** review the lock file afterwards; approve only the main frameworks.
- **AI SDLC importance: High.** Agents add packages easily. Check the publisher as well: `cn` had a suspiciously short name but does belong to shadcn.

### O3
**Ask separately before public or lasting actions**
- **What:** the push, the GitHub rule and the temporary PR each waited for a clear yes.
- **Why:** approving a plan for local work is not the same as approving public changes.
- **Alternatives:** one approval for everything; technical limits on what the agent may run.
- **AI SDLC importance: High.** Local work is easy to undo. Closed PRs stay visible in a public repo.

### O4
**Keep a log and decision notes per slice**
- **What:** the log holds results and time. This file holds reasons.
- **Why:** a new agent session does not remember earlier conversations.
- **Alternatives:** one file per decision (the usual ADR format); rely on PR descriptions.
- **AI SDLC importance: Medium.** Written reasons stop a later session from undoing a choice it does not understand.

### O5
**Explain new patterns while the owner is learning**
- **What:** CLAUDE.md asks for an explanation of every React and TypeScript pattern.
- **Why:** the owner is new to both and must be able to review the code.
- **Alternatives:** choose a familiar frontend approach; accept lighter review.
- **AI SDLC importance: Medium.** Code its owner cannot read has not really been reviewed.

## Known gaps
Not covered by slice 0. None is planned yet; each needs its own decision.

| Gap | Why it matters | Possible response |
|---|---|---|
| gitleaks looks for keys and tokens, not financial data | A real bank export would pass the scan | Block data file types in CI; review test data |
| The ban on reading `data/` is only an instruction | An agent could still open it by mistake | Deny access in the agent's permission settings |
| CI runs on PRs, not on `main` after a merge, and branches need not be up to date | Two PRs that pass separately could break `main` together | Require up-to-date branches, or also run CI on `main` |
| Any program on the computer can call the API, and the app does not check the requested host name | A malicious web page might reach a local app through tricks such as DNS rebinding | Accept only known host names, before real data is stored |
| FastAPI's `/docs` page loads files from an outside service | A local-only app contacts the internet when that page is opened | Turn the page off or host the files locally |
| Dependency audits are manual | New vulnerabilities go unnoticed | Dependabot, or a scheduled audit |
| The frontend has type checks but no linter | Some React mistakes are not caught | Decide on ESLint or a similar tool |

## Reusable rules
Written so they can be copied into a CLAUDE.md or a skill.

**Planning**
1. Check the real environment (tool versions, repo visibility, existing protection) before proposing a plan. ([T4](#t4))
2. List every gap in the spec with a proposed answer. Never fill one silently. ([F2](#f2))
3. For each dependency, give its purpose, whether it is pre-approved, and who publishes it. ([O2](#o2))
4. Name risky tools and their fallback in the plan. ([T5](#t5))
5. Map every acceptance check to the test or evidence that will prove it. ([O1](#o1))

**Building**
1. Build a skeleton with CI before the first feature. ([F1](#f1))
2. Show each test failing before writing the code. ([T1](#t1))
3. Install a tool only when the current slice uses it, unless the owner decides otherwise. ([A5](#a5), [D1](#d1))
4. Design loading, success and error states for every page that loads data. ([D3](#d3))
5. After adding files with a tool, check that git sees all of them. ([D1](#d1))

**Verifying**
1. Turn critical rules into tests or platform settings, not only written instructions. ([S1](#s1), [C1](#c1))
2. When a check fails or passes, confirm the cause before reporting it. ([C2](#c2))
3. Trigger each protection once on purpose. ([C2](#c2))
4. Test from a fresh clone, with the documented command. ([T2](#t2))
5. If a report was wrong, correct it where it was published. ([C2](#c2))

**Working together**
1. Get separate approval for anything public or hard to undo. ([O3](#o3))
2. Put critical logic in the language the reviewer knows best. ([A1](#a1))
3. Record what was decided, by whom and why, while it is fresh. ([O4](#o4))

## Setup checklist
- [ ] Spec with numbered acceptance checks and non-goals
- [ ] Agent instructions: workflow, stack, architecture rules, commands, "never" list
- [ ] Approved plan: files, dependencies with reasons, evidence per check
- [ ] Language versions pinned and lock files committed
- [ ] One start command, used by the end-to-end test
- [ ] Tests shown failing, then passing
- [ ] CI: lint, tests, build, generated-code check, secret scan
- [ ] CI tools pinned to hashes; read-only permissions
- [ ] Merge rule on the main branch, proven with a failing test
- [ ] Real data kept out of git and out of the agent's reach
- [ ] Log entry and decision notes written

## Which parts could become skills
Suggestions only. One slice is little evidence, so confirm them on another before generalising.

| Possible skill | Based on | What it would do |
|---|---|---|
| Plan a slice | O1, O2, F2, T5 | Turn a spec into a plan with gaps, dependencies and evidence per check |
| Verify acceptance checks | C2, T1, T2 | Collect real output per check and confirm the cause of each result |
| Set up CI protection | C1 to C4, S3, S4 | Create the workflow and merge rule, then prove the block |
| Record decisions | O4 | Write a file like this one from the plan, PR and conversation |
