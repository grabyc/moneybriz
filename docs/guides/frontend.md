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
| `src/App.tsx` | Chooses which page to show from the address |
| `src/AccountsPage.tsx` | The start page: loads the accounts and opens the form |
| `src/AccountList.tsx` | The list, with one table and total per currency |
| `src/AccountForm.tsx` | The form for adding and editing |
| `src/EditAccount.tsx` | The Edit button of a row, and its dialog |
| `src/AccountPage.tsx` | The page of one account: balances, upcoming and past movements |
| `src/MovementList.tsx` | A table of movements with the balance after each one, used for both |
| `src/MovementForm.tsx` | The form for adding and editing a movement or a transfer |
| `src/MovementFields.tsx`, `src/TransferFields.tsx` | The part of that form that changes: payee and category, or From and To |
| `src/LockedMovement.tsx` | What can't change while it is reconciled, shown as text |
| `src/EditMovement.tsx` | The Edit button of a movement, and its dialog |
| `src/ReconciledBox.tsx` | The checkbox that marks a movement as reconciled |
| `src/DeleteQuestion.tsx` | The delete button, and the question it asks. For accounts, movements and transfers |
| `src/DateField.tsx` | The date field and its calendar, used by both forms |
| `src/Balance.tsx`, `src/Choice.tsx`, `src/SelectField.tsx`, `src/FieldError.tsx` | Small shared parts: an amount with its colour, one option of a group, a list to choose from, the message under a field |
| `src/describe.ts` | Links a field to its help and error, for screen readers |
| `src/typeNames.ts` | How each account type is shown |
| `src/App.test.tsx` | Tests for the start page, the list and the account form |
| `src/AccountPage.test.tsx` | Tests for the account page and the movement form |
| `src/Transfers.test.tsx` | Tests for transfers |
| `e2e/accounts.spec.ts` | Test for the whole app: adding an account |
| `e2e/edit-accounts.spec.ts` | The same for editing and deleting |
| `e2e/movements.spec.ts` | The same for movements, and for reload and Back |
| `e2e/transfers.spec.ts` | The same for transfers, looking at both accounts |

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

Read the files in this order. The excerpts are shortened with `…`.

### App.tsx: which page to show

```tsx
const [address, setAddress] = useState(window.location.hash)
…
const id = address.match(/^#\/accounts\/(\d+)$/)?.[1]
```
`window.location.hash` is the end of the address, from `#`. For `#/accounts/3`, `id` is `"3"`. For anything else it is `undefined`, and the start page is shown. `?.[1]` takes the part in parentheses, if there was a match.

**Listening, and stopping**
```tsx
window.addEventListener('hashchange', addressChanged)
return () => window.removeEventListener('hashchange', addressChanged)
```
Links and the Back button change the address without loading the page again, so `App` listens for the change. The function an effect **returns** is its clean-up: React runs it when the component goes away.

**A key that starts again**
```tsx
{id ? <AccountPage key={id} id={Number(id)} /> : <AccountsPage />}
```
When `key` changes, React throws the old component away and starts a new one. Without it, moving from one account to another could show the first one's data for a moment.

### AccountsPage.tsx: the start page

**Imports**
```tsx
import { useEffect, useRef, useState } from 'react'
…
import { listAccounts, type AccountsOverview } from '@/client'
```
Similar to Python's `from … import …`. `listAccounts` is a generated function that calls the API. `AccountsOverview` is a **type**: it describes what the answer looks like (the accounts and the totals), and disappears when the page is built.

**The component**
```tsx
export default function AccountsPage() {
```
A component is a function that returns what to show. `export default` lets other files import it.

**State**
```tsx
const [overview, setOverview] = useState<AccountsOverview | null>(null)
```
- State is what the component remembers. `overview` is the current value, and `setOverview` changes it. Changing it makes React run the function again and update the page.
- `<AccountsOverview | null>` says which values are allowed: the API's answer, or `null`. Here `null` means "not loaded yet", which is different from an empty list.

**Loading data**
```tsx
async function load() {
  const { data } = await listAccounts()
  setFailed(!data)
  if (data) setOverview(data)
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
{overview?.accounts.length === 0 && <p>No accounts yet. Add your first one to start.</p>}
```
- This is **JSX**: HTML-like syntax inside TypeScript. Curly braces hold code.
- `condition && <p>…</p>` shows the paragraph only when the condition is true.
- `overview?.accounts` is safe when `overview` is `null`: it gives "nothing" instead of an error.

### AccountList.tsx: splitting the page into parts

**Props**
```tsx
type ListProps = AccountsOverview & { onSaved: () => void; onDeleted: () => void }
…
export default function AccountList(props: ListProps) {
```
Props are a component's inputs, and `type` gives their description a name. `&` joins two descriptions: here, everything in the API's answer plus two more props.

`AccountsPage` passes them like HTML attributes: `<AccountList {...overview} onSaved={load} … />`. The three dots pass every part of `overview` as its own prop, like `**overview` in a Python call.

A prop can be a function. When an account is saved, the row calls `onSaved()`, and `AccountsPage` decides what happens: load the list again. The type `() => void` means "takes nothing, returns nothing".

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

**The total row**
```tsx
const ownTotal = totals.find((total) => total.currency === currency)
```
`find` gives the first item that matches, or `undefined` if there is none. That is why the row is drawn with `ownTotal && …`.

```tsx
<tfoot>
  <tr className="border-t font-semibold">
    <th scope="row" colSpan={2} className="py-3 pr-4 text-left font-semibold">
```
`tfoot` is the part of an HTML table for totals. `scope="row"` tells screen readers that "Total" names the row. `colSpan={2}` makes it fill the Nickname and Type columns. The amount comes from the backend: the page never adds money.

**Hidden text**
```tsx
<span className="sr-only">{meaning}</span>
```
From `Balance.tsx`, which both pages use for amounts. Not visible, but screen readers announce it: "-80.000,00 owed".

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

**Fields that can't change**

When an account has movements, `LockedFields` shows its type and currency as text. `<input type="hidden">` still sends them, so the backend always receives the whole form, and still checks it.

**Notice what is missing:** the form has no rules about amounts, dates or nicknames. It only shows the messages the backend sends.

### DateField.tsx: a text field with a calendar

**Passing everything along**
```tsx
type Props = ComponentProps<typeof Input> & { initial?: string; yearsAhead?: number }
…
export default function DateField({ initial, yearsAhead = 0, ...props }: Props) {
  …
  <Input {...props} … />
```
`ComponentProps<typeof Input>` means "the same props that `Input` takes", and `&` adds two more. `{ initial, yearsAhead = 0, ...props }` takes those two out and keeps the rest together. `= 0` is the value when nothing is given. `{...props}` passes them all on, like `**kwargs` in Python.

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

### EditAccount.tsx and DeleteQuestion.tsx: a dialog per row

**Each row has its own state**

Every row draws its own `EditAccount`, and each one remembers if its dialog is open. Closing the dialog removes the form, so unsaved changes are discarded.

**A ref that remembers**
```tsx
const deleted = useRef(false)
```
A ref can also hold a value. Unlike state, changing it does not redraw the page. Here it remembers that the account was deleted until the dialog has closed. Then the page moves the focus to "Add account", because the Edit button is gone.

**A question before deleting**

`AlertDialog` is a dialog for decisions. It puts the focus on Cancel, and clicking outside does not close it.

**A prop that does the work**
```tsx
remove={() => deleteAccount({ path: { account_id: account.id } })}
```
`DeleteQuestion` asks and shows errors, but doesn't know what it deletes. It calls `remove`, a function it receives. Movements pass a different one, so there is only one question to test and review.

### AccountPage.tsx: two answers at once

```tsx
const [account, choices] = await Promise.all([
  getAccount({ path: { account_id: id } }),
  getMovementOptions(),
])
```
`Promise.all` sends both requests together and waits for both answers. The form gets its categories this way, so it can never open without them.

### MovementForm.tsx: one field that depends on another

It works like `AccountForm`, with one difference: the categories depend on the direction.

```tsx
function choose(chosen: Kind) {
  setKind(chosen)
  setCategory('')
}
```
The category is a **controlled** field, like the date, because two things change it: the person, and choosing another direction. The categories themselves come from the backend.

**A type with a few allowed values**
```tsx
type Kind = 'money_out' | 'money_in' | 'transfer'
```
`|` means "or". A typo such as `'transfers'` stops the build.

**Parts that change**
```tsx
{!isTransfer && (
  <MovementFields
```
Date, amount and note are always there, so what was typed in them stays when you change the choice. `MovementFields` and `TransferFields` take turns. Everything is still inside one `<form>`, so there is one Save button and one place that handles errors.

**Suggestions without extra code**
```tsx
<datalist id="payees">
```
The browser shows these while you type in the field that has `list="payees"`. Any other text is accepted too.

**Adding something only sometimes**
```tsx
const conversion = converts ? { query: { convert: true } } : {}
```
`...conversion` then adds it to the request, or adds nothing when the object is empty. `converts` is true when the choice is no longer the one the movement was saved with.

### TransferFields.tsx: two fields from one fact

```tsx
const [other, setOther] = useState(String(movement?.other_side?.account_id ?? ''))
const [goesOut, setGoesOut] = useState(movement?.direction !== 'money_in')
```
The account of the page is always From or To. So the form doesn't remember From and To. It remembers the other account, and whether the money goes out, and works the two lists out from that:

```tsx
value={goesOut ? here : other}
…
value={goesOut ? other : here}
```
If you choose another account in From, this one moves to To by itself. A wrong pair can't be chosen, so it needs no message. The backend still checks.

**What goes between the tags**
```tsx
children: ReactNode
```
In `SelectField`, `children` is whatever is written between `<SelectField>` and `</SelectField>`: here, the options. `ReactNode` means "anything React can show".

### ReconciledBox.tsx: a checkbox that saves by itself

```tsx
const [saving, setSaving] = useState<boolean | null>(null)
```
The new value while it is being saved, and `null` the rest of the time.

```tsx
checked={saving ?? movement.reconciled}
```
`a ?? b` means "`a`, unless it is `null` or `undefined`; then `b`". So the checkbox shows the new value at once, without waiting. When saving ends, `saving` is `null` again and the checkbox shows what the backend has: the new value, or the old one if it failed. This is called an **optimistic update**.

**Telling the parent**
```tsx
onProblem(text)
```
The checkbox is too small to show a message, so it hands the text to `MovementList`, which keeps it in its own state and shows it above the table.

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
