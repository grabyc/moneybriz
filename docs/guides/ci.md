# Guide: CI

[← The whole picture](README.md) · [Backend](backend.md) · [Frontend](frontend.md)

**On this page**
1. [How CI works](#1-how-ci-works)
2. [When a job turns red](#2-when-a-job-turns-red)

## 1. How CI works

CI (continuous integration) runs your checks on GitHub's computers, so the result does not depend on yours. GitHub's tool for this is **GitHub Actions**, and it reads `.github/workflows/ci.yml`.

| Word | Meaning | In our file |
|---|---|---|
| **Workflow** | The whole file | `CI` |
| **Trigger** (`on:`) | When it runs | `pull_request`: when a PR opens or gets new commits |
| **Job** | A group of steps on its own fresh computer | `backend`, `frontend`, `client`, `e2e`, `secrets` |
| **Step** | One command or action | `run: uv run pytest` |
| **Action** (`uses:`) | A ready-made step someone published | `actions/checkout`, which downloads the repo |

**Reading one job**
```yaml
backend:
  runs-on: ubuntu-latest          # A fresh Linux computer
  timeout-minutes: 10             # Stop if something hangs
  defaults:
    run:
      working-directory: backend  # Run the commands in this folder
  steps:
    - uses: actions/checkout@3d3c42e… # v7.0.1    Download the repo
    - uses: astral-sh/setup-uv@36300ba… # v10.4.2 Install uv
    - run: uv sync --locked       # Install the exact locked packages
    - run: uv run ruff check      # Lint
    - run: uv run ruff format --check
    - run: uv run pytest          # Tests
```
- The long code after `@` identifies one exact version of the action. It is shortened here.
- Jobs run at the same time. Steps inside a job run in order and **stop at the first failure**.

**What each job tells you**
| Job | Question it answers |
|---|---|
| `backend` | Is the Python code clean, and do its tests pass? |
| `frontend` | Do the component tests pass, and does the page build? |
| `client` | Does the committed client match the API? |
| `e2e` | Does the real app work from start to finish? |
| `secrets` | Did anyone commit a key or token? |

**CI reports; the rule blocks.** The workflow only marks jobs green or red. A separate GitHub setting (Settings → Rules) stops a merge into `main` until all five are green.

## 2. When a job turns red

1. Open the PR and click the red job. GitHub opens the step that failed.
2. **Read which step failed.** Later steps did not run, so you know nothing about them yet.
3. Find the first error in the log. Later errors are often consequences.
4. Run the same command on your computer. Load Node first with `nvm use`, then use the table below from the repo root.
5. Fix, commit and push. CI runs again by itself.

| Red job | Command to run |
|---|---|
| `backend` | `(cd backend && uv run ruff check && uv run ruff format --check && uv run pytest)` |
| `frontend` | `(cd frontend && npm test && npm run build)` |
| `client` | `scripts/generate-client.sh`, then commit the changed files |
| `e2e` | `(cd frontend && npm run e2e)` |
| `secrets` | Do not just delete the secret: it stays in the git history. Cancel it where it was issued first |

**A real example from slice 0:** to prove that a failing test blocks a merge, we opened a PR with a test containing `assert False`. The job went red, but at `ruff check`, which does not accept that style. The test never ran, so the first "proof" proved something else.

To see jobs fail on purpose, do the [exercises](README.md#3-try-it-yourself).

**Official documentation:** [GitHub Actions](https://docs.github.com/en/actions)
