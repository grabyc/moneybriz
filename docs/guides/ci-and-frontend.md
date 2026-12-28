# Guide: how the CI and the frontend work

For someone who knows programming basics but is new to GitHub Actions, React and TypeScript.
It describes the repo as it was at the end of slice 1. Open each file next to this guide as you read.

**Contents**
1. [The whole picture](#1-the-whole-picture)
2. [What the frontend tools do](#2-what-the-frontend-tools-do)
3. [What each frontend file is for](#3-what-each-frontend-file-is-for)
4. [Reading the page's code](#4-reading-the-pages-code)
5. [How CI works](#5-how-ci-works)
6. [When a job turns red](#6-when-a-job-turns-red)
7. [Try it yourself](#7-try-it-yourself)
8. [How to review a frontend change](#8-how-to-review-a-frontend-change)
9. [Glossary](#9-glossary)

## 1. The whole picture

**When you run `./start.sh`:**
1. It checks that Node and uv are available, and installs any missing packages.
2. The **build** turns the files in `frontend/src/` into plain files in `frontend/dist/`. Browsers cannot run TypeScript or JSX directly.
3. Python starts FastAPI at `http://127.0.0.1:8000`.

**When you open the page:**
1. The browser asks for `/`. FastAPI sends `index.html` from `dist/`.
2. The page loads its JavaScript, and React draws `Loading…`.
3. The page asks for `/api/accounts`. FastAPI reads the data file and answers with the accounts, already sorted and formatted.
4. React replaces `Loading…` with the list.

**When you save an account:** the page sends what you typed. FastAPI checks it, then either saves it or answers with one message per wrong field.

Node is only needed to build and test. Once built, the app is Python plus files the browser reads.

## 2. What the frontend tools do

| Tool | Its job | Closest thing in the backend |
|---|---|---|
| **TypeScript** | JavaScript plus types. Finds mistakes before the code runs | Type hints with a checker that can stop the build |
| **React** | Draws the page from functions called components | None |
| **Vite** | Builds `src/` into `dist/` | None |
| **Tailwind** | Styles elements through short class names, such as `p-6` for padding | None |
| **shadcn/ui** | Copies ready-made components, such as `Card`, into the repo | None |
| **openapi-ts** | Writes the API client from the backend's schema | None |
| **Vitest** | Tests components in a simulated browser | pytest |
| **Playwright** | Tests the running app in a real browser | None |
| **npm** | Installs packages and runs scripts | uv |

## 3. What each frontend file is for

**Files you will read and change often**
| File | Purpose |
|---|---|
| `src/App.tsx` | The page: loads the accounts and opens the form |
| `src/AccountList.tsx` | The list, with one table per currency |
| `src/AccountForm.tsx` | The form in the dialog |
| `src/App.test.tsx` | Tests for the page, the list and the form |
| `e2e/accounts.spec.ts` | Test for the whole app |

**Files you will rarely touch**
| File | Purpose |
|---|---|
| `index.html` | The nearly empty page that React fills |
| `src/main.tsx` | Puts `App` into `index.html` |
| `src/index.css` | Loads Tailwind and defines the theme colours |
| `src/components/ui/` | Card, Button, Dialog, Input, Label, Popover and Calendar. Added by shadcn/ui, but yours to edit |
| `src/lib/utils.ts` | A small helper that shadcn/ui components can use |

**Settings**
| File | Purpose |
|---|---|
| `package.json` | The packages, and the scripts behind `npm test` and `npm run build` |
| `tsconfig.json` | TypeScript rules. `"strict": true` turns on the stricter checks |
| `vite.config.ts` | Build and Vitest settings. Defines `@` as a short name for `src/` |
| `playwright.config.ts` | Tells Playwright to start the app with `../start.sh` and a temporary data folder |
| `openapi-ts.config.ts` | Where the client generator reads and writes |
| `components.json` | Where shadcn/ui puts new components |

**Never edit by hand**
| File | Made by |
|---|---|
| `openapi.json` | `scripts/generate-client.sh`, from the FastAPI code |
| `src/client/` | The same script, from `openapi.json` |
| `package-lock.json` | npm. Records the exact version of every package |
| `dist/`, `node_modules/` | The build and npm. Not in git |

`.ts` is a TypeScript file. `.tsx` is a TypeScript file that also contains JSX.

## 4. Reading the page's code

Read the four files in this order. The excerpts are shortened with `…`.

### App.tsx: the page

**Imports**
```tsx
import { useEffect, useState } from 'react'
import { listAccounts, type AccountView } from '@/client'
```
Similar to Python's `from … import …`. `listAccounts` is a generated function that calls the API. `AccountView` is a **type**: it describes what an account looks like, and disappears when the page is built.

**The component**
```tsx
export default function App() {
```
A component is a function that returns what to show. `export default` lets other files import it.

**State**
```tsx
const [accounts, setAccounts] = useState<AccountView[] | null>(null)
```
- State is what the component remembers. `accounts` is the current value, and `setAccounts` changes it. Changing it makes React run the function again and update the page.
- `<AccountView[] | null>` says which values are allowed: a list of accounts, or `null`. Here `null` means "not loaded yet", which is different from an empty list.

**Loading data**
```tsx
async function load() {
  const { data } = await listAccounts()
  setFailed(!data)
  if (data) setAccounts(data)
}

useEffect(() => {
  load()
}, [])
```
- `async` and `await` work as in Python: wait for the answer without freezing the page.
- `const { data } = …` takes one part out of the result. It is empty when the call failed.
- `useEffect` runs code after the page is drawn. `[]` means "only once".

**Showing one thing or another**
```tsx
{accounts?.length === 0 && <p>No accounts yet. Add your first one to start.</p>}
```
- This is **JSX**: HTML-like syntax inside TypeScript. Curly braces hold code.
- `condition && <p>…</p>` shows the paragraph only when the condition is true.
- `accounts?.length` is safe when `accounts` is `null`: it gives "nothing" instead of an error.

### AccountList.tsx: splitting the page into parts

**Props**
```tsx
export default function AccountList({ accounts }: { accounts: AccountView[] }) {
```
Props are a component's inputs. `App` passes them like HTML attributes: `<AccountList accounts={accounts} />`.

**Drawing a list**
```tsx
{own.map((account) => (
  <AccountRow key={account.id} account={account} />
))}
```
`map` makes one row per account, like a Python list comprehension. `key` tells React which row is which when the list changes.

**Hidden text**
```tsx
<span className="sr-only">{account.balance_meaning}</span>
```
Not visible, but screen readers announce it: "-80.000,00 owed".

### AccountForm.tsx: sending what the user typed

**A component that reports back**
```tsx
export default function AccountForm({ onSaved }: { onSaved: () => void }) {
```
A prop can be a function. The form calls `onSaved()`, and `App` decides what happens: close the dialog and reload. The type `() => void` means "takes nothing, returns nothing".

**Reading the form**
```tsx
event.preventDefault() // Stop the browser from reloading the page.
const typed = new FormData(event.currentTarget)
```
The browser already remembers what was typed, so React does not need to. `FormData` collects it when you save. This is also why the input stays after an error.

**A ref**
```tsx
const form = useRef<HTMLFormElement>(null)
```
A ref points to a real element on the page. Here it is used to move to the first wrong field.

**An effect that depends on something**
```tsx
useEffect(() => {
  …
}, [errors])
```
`[errors]` means "run again each time `errors` changes".

**Notice what is missing:** the form has no rules about amounts, dates or nicknames. It only shows the messages the backend sends.

### DateField.tsx: a text field with a calendar

**Passing everything along**
```tsx
export default function DateField(props: ComponentProps<typeof Input>) {
  …
  <Input {...props} … />
```
`ComponentProps<typeof Input>` means "the same props that `Input` takes". `{...props}` passes them all on, like `**kwargs` in Python.

**A controlled input**
```tsx
const [text, setText] = useState(() => toText(new Date()))
…
value={text}
onChange={(event) => setText(event.target.value)}
```
- In the other fields, the browser remembers what was typed. Here React does, because two things change the text: typing, and picking a day.
- `() => toText(new Date())` is a function, so React works out today's date only once, when the form opens.

**A value worked out from state**
```tsx
const date = toDate(text)
```
This runs each time the text changes, so the calendar always matches the field. It needs no state of its own. `toDate` only tells the calendar where to open. The backend still decides if the date is valid.

**A pop-up**
```tsx
<Popover open={open} onOpenChange={setOpen}>
```
`open` says if the calendar is visible. `Popover` calls `setOpen` when you click the button, click outside or press Esc. `pick` also closes it.

## 5. How CI works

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

## 6. When a job turns red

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

## 7. Try it yourself

About 10 minutes, and nothing is pushed. Start with a clean state: `git status` must show no changes in `backend/` or `frontend/`, because the undo command discards them. Stop the app if it is running.

### Exercise 1: change how amounts look
In `backend/src/moneybriz/money.py`, find the last line of `format_amount` and change `.replace(",", ".")` to `.replace(",", " ")`, so amounts show a space instead of a dot. Guess which tests fail, then run the backend, frontend and end-to-end tests.

<details>
<summary>Result</summary>

| Check | Result | Why |
|---|---|---|
| pytest | 9 fail | They expect the exact format |
| Vitest | Passes | It uses a fake API with its own amounts |
| Playwright | Fails | It gets `-80 000,00` from the real API |

</details>

Undo: `git restore backend frontend`

### Exercise 2: rename a field
In `backend/src/moneybriz/app.py`, change `is_debt: bool` to `in_debt: bool`, and `is_debt=is_debt(` to `in_debt=is_debt(`. Then run:
```sh
scripts/generate-client.sh
(cd frontend && npm run build)
(cd frontend && npm test)
```

<details>
<summary>Result</summary>

The build stops. The first error is:
```
src/AccountList.tsx(54,25): error TS2551: Property 'is_debt' does not exist on type 'AccountView'. Did you mean 'in_debt'?
```
TypeScript found the exact line that would have shown debt in black, without opening the page. This is why the client is generated.

Vitest **still passes**, because its fake API returns the old field. A passing test with a fake does not prove that the real parts fit together. The build and Playwright cover that.

</details>

Undo: `git restore backend frontend`

## 8. How to review a frontend change

You do not need to understand every line. Check these in order:

1. **Files:** does each changed file belong to the spec? Were generated files changed only by the script?
2. **Tests:** read them first. Do they match the spec's examples? Was any test removed or loosened?
3. **States:** what does the page show while loading, on success, on error, and when there is no data?
4. **Logic:** is there any validation or money calculation? It belongs in the backend.
5. **API calls:** do they all come from `@/client`? A handwritten `fetch` breaks the rule.
6. **Packages:** is there anything new in `package.json`? It needs a reason.
7. **Look at it:** run `./start.sh` and use the page.

Mark anything you cannot explain and ask. Useful questions for an AI agent:
- "What would the user see if this line were missing?"
- "Which test fails if I remove this?"
- "Is there a simpler way to write this component?"

## 9. Glossary

| Term | Meaning |
|---|---|
| **Build** | Turning source code into files the browser can run |
| **Client** | Code that calls an API |
| **Component** | A function that returns part of a page |
| **Effect** | Code React runs after drawing |
| **End-to-end test** | A test that uses the whole running app |
| **JSX** | HTML-like syntax inside TypeScript |
| **Lint** | Automatic checks for mistakes and style |
| **Lock file** | The exact version of every installed package |
| **Mock** | A stand-in for a real part, used in tests |
| **OpenAPI schema** | A description of an API that programs can read |
| **Props** | The inputs of a component |
| **Ref** | A pointer to a real element on the page |
| **State** | Values a component remembers. Changing one redraws it |

**Official documentation:** [React](https://react.dev/learn) · [TypeScript](https://www.typescriptlang.org/docs/) · [Tailwind](https://tailwindcss.com/docs) · [GitHub Actions](https://docs.github.com/en/actions)
