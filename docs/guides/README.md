# Guide: the whole picture

For someone who knows basic Python but is new to web apps, React, TypeScript and GitHub Actions.
These guides describe the repo as it is after the first part of slice 2b, when accounts, income, spending and transfers can be recorded, and the data has backups. Open each file next to the guide as you read.

**Which guide to read**
| You want to | Read |
|---|---|
| Understand how the parts fit together | This page |
| Read or review Python code | [Backend](backend.md) |
| Read or review the page's code | [Frontend](frontend.md) |
| Understand the checks on a pull request, or fix a red one | [CI](ci.md) |
| See the design, with diagrams | [Architecture](../architecture/README.md) |
| Know why something was decided | [Decisions](../decisions/) |

**On this page**
1. [How the app works](#1-how-the-app-works)
2. [Map of the repo](#2-map-of-the-repo)
3. [Try it yourself](#3-try-it-yourself)
4. [Glossary](#4-glossary)

## 1. How the app works

**When you run `./start.sh`:**
1. It checks that Node and uv are available, and installs any missing packages.
2. The **build** turns the files in `frontend/src/` into plain files in `frontend/dist/`. Browsers cannot run TypeScript or JSX directly.
3. Python copies the data file, if it changed since the last copy and today has none yet.
4. Python starts FastAPI at `http://127.0.0.1:8000`.

**When you open the page:**
1. The browser asks for `/`. FastAPI sends `index.html` from `dist/`.
2. The page loads its JavaScript, and React draws `Loading…`.
3. The page asks for `/api/accounts`. FastAPI reads the data file and answers with the accounts and one total per currency, already sorted and formatted.
4. React replaces `Loading…` with the list.

**When you save an account:** the page sends what you typed. FastAPI checks it, then either saves it or answers with one message per wrong field. Editing works the same way.

Node is only needed to build and test. Once built, the app is Python plus files the browser reads.

**The rule behind the design:** the backend decides, and the page displays. That is why the backend guide is about rules and the frontend guide is about showing things.

## 2. Map of the repo

| Place | What it holds |
|---|---|
| `backend/` | The Python code and its tests. See the [backend guide](backend.md) |
| `frontend/` | The page's code and its tests. See the [frontend guide](frontend.md) |
| `frontend/src/client/` | Where the two meet: code generated from the backend, used by the page |
| `.github/workflows/ci.yml` | The checks that run on every pull request. See the [CI guide](ci.md) |
| `specs/` | What to build. The source of truth |
| `docs/` | These guides, the architecture, the reasons behind decisions, and a log of each slice |
| `scripts/` | Generates the client, and checks that it is up to date |
| `data/` | The household's real data and its backups. Not in git |
| `start.sh` | Installs, builds and starts the app |
| `restore.sh` | Goes back to a backup |
| `CLAUDE.md` | Rules and commands for the AI agent, useful for people too |

## 3. Try it yourself

About 10 minutes, and nothing is pushed. Start with a clean state: `git status` must show no changes in `backend/` or `frontend/`, because the undo command discards them. Stop the app if it is running.

### Exercise 1: change how amounts look
In `backend/src/moneybriz/money.py`, find the last line of `format_amount` and change `.replace(",", ".")` to `.replace(",", " ")`, so amounts show a space instead of a dot. Guess which tests fail, then run the backend, frontend and end-to-end tests.

<details>
<summary>Result</summary>

| Check | Result | Why |
|---|---|---|
| pytest | About 70 fail | They expect the exact format |
| Vitest | Passes | It uses a fake API with its own amounts |
| Playwright | 4 of 5 tests fail | The first gets `-80 000,00` from the real API |

</details>

Undo: `git restore backend frontend`

### Exercise 2: rename a field
In `backend/src/moneybriz/views.py`, change `is_debt: bool` to `in_debt: bool`, and `is_debt=is_debt(` to `in_debt=is_debt(`. Then run:
```sh
scripts/generate-client.sh
(cd frontend && npm run build)
(cd frontend && npm test)
```

<details>
<summary>Result</summary>

The build stops. The first error is:
```
src/AccountList.tsx(74,56): error TS2551: Property 'is_debt' does not exist on type 'BalanceView'. Did you mean 'in_debt'?
```
TypeScript found the exact line that would have shown a negative total in black, without opening the page. This is why the client is generated.

Vitest **still passes**, because its fake API returns the old field. A passing test with a fake does not prove that the real parts fit together. The build and Playwright cover that.

</details>

Undo: `git restore backend frontend`

## 4. Glossary

| Term | Meaning |
|---|---|
| **Build** | Turning source code into files the browser can run |
| **Client** | Code that calls an API |
| **Component** | A function that returns part of a page |
| **Effect** | Code React runs after drawing |
| **End-to-end test** | A test that uses the whole running app |
| **Endpoint** | One address of the API, such as `GET /api/accounts` |
| **Fixture** | Something pytest prepares for a test, such as an empty data folder |
| **Hash** | The end of an address, from `#`. The browser keeps it to itself and doesn't send it to the server |
| **JSX** | HTML-like syntax inside TypeScript |
| **Lint** | Automatic checks for mistakes and style |
| **Lock file** | The exact version of every installed package |
| **Middleware** | Code that sees every request before the endpoints do |
| **Mock** | A stand-in for a real part, used in tests |
| **Model** | A class that describes the shape of some data |
| **OpenAPI schema** | A description of an API that programs can read |
| **Props** | The inputs of a component |
| **Ref** | A pointer to a real element on the page |
| **State** | Values a component remembers. Changing one redraws it |
