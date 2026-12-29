# Guide: the frontend

[← The whole picture](README.md) · [Backend](backend.md) · [CI](ci.md)

The frontend is the page you see in the browser. It lives in `frontend/`.

**On this page**
1. [What the frontend tools do](#1-what-the-frontend-tools-do)
2. [What each frontend file is for](#2-what-each-frontend-file-is-for)
3. [Reading the page's code](#3-reading-the-pages-code)
4. [How to review a frontend change](#4-how-to-review-a-frontend-change)

## 1. What the frontend tools do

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

## 2. What each frontend file is for

**Files you will read and change often**
| File | Purpose |
|---|---|
| `src/App.tsx` | The page: loads the accounts and opens the form |
| `src/AccountList.tsx` | The list, with one table per currency |
| `src/AccountForm.tsx` | The form for adding and editing |
| `src/EditAccount.tsx` | The Edit button of a row, and its dialog |
| `src/DeleteAccount.tsx` | The delete button, and the question it asks |
| `src/DateField.tsx` | The date field and its calendar, used by the form |
| `src/App.test.tsx` | Tests for the page, the list and the form |
| `e2e/accounts.spec.ts` | Test for the whole app: adding an account |
| `e2e/edit-accounts.spec.ts` | The same for editing and deleting |

**Files you will rarely touch**
| File | Purpose |
|---|---|
| `index.html` | The nearly empty page that React fills |
| `src/main.tsx` | Puts `App` into `index.html` |
| `src/index.css` | Loads Tailwind and defines the theme colours |
| `src/components/ui/` | Card, Button, Dialog, Alert dialog, Input, Label, Popover and Calendar. Added by shadcn/ui, but yours to edit |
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

## 3. Reading the page's code

Read the six files in this order. The excerpts are shortened with `…`.

### App.tsx: the page

**Imports**
```tsx
import { useEffect, useRef, useState } from 'react'
…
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
type ListProps = { accounts: AccountView[]; onSaved: () => void; onDeleted: () => void }
…
export default function AccountList(props: ListProps) {
```
Props are a component's inputs, and `type` gives their description a name. `App` passes them like HTML attributes: `<AccountList accounts={accounts} … />`.

A prop can be a function. When an account is saved, the row calls `onSaved()`, and `App` decides what happens: load the list again. The type `() => void` means "takes nothing, returns nothing".

**Drawing a list**
```tsx
{own.map((account) => (
  <AccountRow
    key={account.id}
    account={account}
    …
  />
))}
```
`map` makes one row per account, like a Python list comprehension. `key` tells React which row is which when the list changes.

**Hidden text**
```tsx
<span className="sr-only">{account.balance_meaning}</span>
```
Not visible, but screen readers announce it: "-80.000,00 owed".

### AccountForm.tsx: sending what the user typed

**One form for adding and editing**
```tsx
type Props = { account?: AccountView; onSaved: () => void }
```
The `?` makes `account` optional. Without it, the form is empty and adds an account. With it, the form starts filled in and saves changes.

```tsx
defaultValue={account?.nickname}
```
The text the field starts with. After that, the browser remembers what is typed.

```tsx
const { data, error } = account
  ? await updateAccount({ path: { account_id: account.id }, body })
  : await createAccount({ body })
```
`condition ? a : b` is Python's `a if condition else b`.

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
type Props = ComponentProps<typeof Input> & { initial?: string }
…
export default function DateField({ initial, ...props }: Props) {
  …
  <Input {...props} … />
```
`ComponentProps<typeof Input>` means "the same props that `Input` takes", and `&` adds one more. `{ initial, ...props }` takes `initial` out and keeps the rest together. `{...props}` passes them all on, like `**kwargs` in Python.

**A controlled input**
```tsx
const [text, setText] = useState(() => initial ?? toText(new Date()))
…
value={text}
onChange={(event) => setText(event.target.value)}
```
- In the other fields, the browser remembers what was typed. Here React does, because two things change the text: typing, and picking a day.
- `initial ?? …` uses the saved date when there is one, and today otherwise.
- `() => …` is a function, so React works this out only once, when the form opens.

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

### EditAccount.tsx and DeleteAccount.tsx: a dialog per row

**Each row has its own state**

Every row draws its own `EditAccount`, and each one remembers if its dialog is open. Closing the dialog removes the form, so unsaved changes are discarded.

**A ref that remembers**
```tsx
const deleted = useRef(false)
```
A ref can also hold a value. Unlike state, changing it does not redraw the page. Here it remembers that the account was deleted until the dialog has closed. Then the page moves the focus to "Add account", because the Edit button is gone.

**A question before deleting**

`AlertDialog` is a dialog for decisions. It puts the focus on Cancel, and clicking outside does not close it.

## 4. How to review a frontend change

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

New words are in the [glossary](README.md#4-glossary).

**Official documentation:** [React](https://react.dev/learn) · [TypeScript](https://www.typescriptlang.org/docs/) · [Tailwind](https://tailwindcss.com/docs)
