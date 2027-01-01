# Architecture: tech stack

The technologies MoneyBriz uses, and why. For what each tool does day to day, see the [backend](../guides/backend.md#1-what-the-backend-tools-do) and [frontend](../guides/frontend.md#1-what-the-frontend-tools-do) guides.

**About the reasons:** they come from the brief, the specs and the decision records. "Not recorded" means nobody wrote the reason down at the time. Most alternatives were considered but not tried.

1. [The app](#1-the-app)
2. [Development and checks](#2-development-and-checks)
3. [Where versions are set](#3-where-versions-are-set)
4. [Adding or changing a technology](#4-adding-or-changing-a-technology)

## 1. The app
What runs when the household uses MoneyBriz.

| Technology | Version | Its job | Why | Alternatives considered |
|---|---|---|---|---|
| **Python** | 3.12 | Language of the backend | The language the owner reviews best ([A1](../decisions/000-setup.md#a1)) | Put the logic in the frontend |
| **FastAPI** | 0.168 | The API, and serving the page | Set in the brief. It describes the API, which makes the [generated client](../decisions/000-setup.md#a2) possible | Not recorded |
| **uvicorn** | 0.58 | The server that runs FastAPI | FastAPI needs one | Not recorded |
| **Pydantic** | 2.14 | Shape of the data entering and leaving the API | Comes with FastAPI. Listed as our own dependency because `app.py` and `views.py` use it directly | Not recorded |
| **SQLModel** | 0.0.53 | Turns database rows into Python objects | Listed in `CLAUDE.md`; the reason was not recorded. [Added only when the first table needed it](../decisions/000-setup.md#a5) | Not recorded |
| **SQLite** | Comes with Python | The database, in a single file | Set in the brief. Suits one local computer: there is no server to run | Not recorded |
| **React** | 19 | Draws the page | Set in the brief | [A frontend approach the owner already knows](../decisions/000-setup.md#o5) |
| **TypeScript** | 6 | JavaScript with types | Set in the brief. [Version 7 crashed the client generator](../decisions/000-setup.md#t5) | Another generator; wait for support |
| **Tailwind** | 4 | Styles | [Included from the start by the owner](../decisions/000-setup.md#d1); the reason was not recorded | Plain CSS |
| **shadcn/ui**, on Radix UI | Copied into the repo | Buttons, dialogs and fields | [Same decision](../decisions/000-setup.md#d1). The components can be read and changed like our own code | A packaged component library |
| **react-day-picker** | 10 | The calendar | [Dates look the same on every computer](../decisions/001-accounts.md#d7), day first | The browser's own date picker |

The page also uses small helpers that shadcn/ui components need: `class-variance-authority`, `cn` and `lucide-react` (icons).

Node is needed only to build and test the page, not while the app runs.

## 2. Development and checks

| Technology | Version | Its job | Why | Alternatives considered |
|---|---|---|---|---|
| **uv** | Not pinned | Installs Python packages | Chosen by the owner; the reason was not recorded | Not recorded |
| **Node** and **npm** | 26 | Build and test the page | The build tools need Node | Not recorded |
| **Vite** | 8 | Builds the page | Set in the brief | Not recorded |
| **openapi-ts** | 0.99.0 | Writes the API client | [Stops anyone from using a field that doesn't exist](../decisions/000-setup.md#a2) | Handwritten calls; `openapi-typescript` |
| **pytest** | 9 | Backend tests | Listed in `CLAUDE.md`; not recorded | Not recorded |
| **Vitest**, Testing Library | 5 | Page tests with a fake API | [Failures and delays are easy to simulate](../decisions/000-setup.md#t3) | A network-level fake, such as MSW |
| **Playwright** | 1.66 | Tests of the whole app in a real browser | [Covers the real start command](../decisions/000-setup.md#t2). It also [found focus bugs that simulated browsers missed](../decisions/001a-edit-accounts.md#t9) | A separate test server |
| **ruff** | 0.17 | Python style and mistakes | Listed in `CLAUDE.md`; not recorded | Not recorded |
| **GitHub Actions** | Pinned to commits | Runs the checks on each pull request | The repo is on GitHub, where a rule can [block failing merges](../decisions/000-setup.md#c1) | Not recorded |
| **gitleaks** | 8.30.1 | Looks for secrets in the whole git history | [A deleted secret is still public](../decisions/000-setup.md#s3) | GitHub's own scanning |

## 3. Where versions are set
The versions above are the ones in use on 2026-12-30. These files are always right:

| What | File |
|---|---|
| Python | `backend/.python-version` |
| Python packages | `backend/pyproject.toml` for the minimum, `backend/uv.lock` for the exact version |
| Node | `.nvmrc` |
| npm packages | `frontend/package.json` for the range, `frontend/package-lock.json` for the exact version |
| CI tools | `.github/workflows/ci.yml` |

The lock files give every computer the same package versions ([T4](../decisions/000-setup.md#t4)).

## 4. Adding or changing a technology
1. Ask the owner first, and say why it is needed. `CLAUDE.md` requires this.
2. Check who publishes the package.
3. Record the reason and the alternatives in `docs/decisions/`.
4. Update this page in the same pull request.
