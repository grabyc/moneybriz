import { useEffect, useRef, useState, type FormEvent } from 'react'
import Choice from './Choice'
import DateField from './DateField'
import { describe } from './describe'
import FieldError from './FieldError'
import LockedMovement from './LockedMovement'
import MovementFields from './MovementFields'
import TransferFields from './TransferFields'
import {
  createMovement,
  createTransfer,
  updateMovement,
  updateTransfer,
  type AccountView,
  type MovementOptions,
  type MovementView,
  type TransferAccount,
} from '@/client'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

// In screen order, so the first wrong field can be found.
const FIELDS = [
  'direction',
  'date',
  'amount',
  'from_account',
  'to_account',
  'payee',
  'category',
  'note',
]

type Kind = 'money_out' | 'money_in' | 'transfer'

type Props = {
  account: AccountView
  accounts: TransferAccount[] // To choose in From and To.
  options: MovementOptions
  movement?: MovementView
  onSaved: () => void
}

// Without a movement, the form adds a new one. With one, it starts filled in and edits it.
// A transfer has the same form, with From and To in place of payee and category.
export default function MovementForm({ account, accounts, options, movement, onSaved }: Props) {
  const wasTransfer = Boolean(movement?.other_side)
  const initialKind: Kind | undefined = wasTransfer ? 'transfer' : movement?.direction
  const [kind, setKind] = useState(initialKind)
  const [category, setCategory] = useState(movement?.category ?? '')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [problem, setProblem] = useState('')
  const [saving, setSaving] = useState(false)
  const form = useRef<HTMLFormElement>(null)

  const isTransfer = kind === 'transfer'
  const word = isTransfer ? 'transfer' : 'movement'
  const converts = movement !== undefined && isTransfer !== wasTransfer
  const locked = movement?.reconciled || movement?.other_side?.reconciled

  // When new errors arrive, move to the first wrong field.
  useEffect(() => {
    const first = FIELDS.find((field) => errors[field])
    form.current?.querySelector<HTMLElement>(`[name="${first}"]`)?.focus()
  }, [errors])

  // Each direction has its own categories, so the chosen one no longer applies.
  function choose(chosen: Kind) {
    setKind(chosen)
    setCategory('')
  }

  // Tells the backend that the change of kind is on purpose, and not an old form in another tab.
  const conversion = converts ? { query: { convert: true } } : {}

  function sendMovement(text: (field: string) => string) {
    const body = {
      direction: text('direction'),
      date: text('date'),
      amount: text('amount'),
      payee: text('payee'),
      category: text('category'),
      note: text('note'),
    }
    return movement
      ? updateMovement({ path: { movement_id: movement.id }, body, ...conversion })
      : createMovement({ path: { account_id: account.id }, body })
  }

  function sendTransfer(text: (field: string) => string) {
    const body = {
      from_account: text('from_account'),
      to_account: text('to_account'),
      date: text('date'),
      amount: text('amount'),
      note: text('note'),
    }
    return movement
      ? updateTransfer({ path: { movement_id: movement.id }, body, ...conversion })
      : createTransfer({ path: { account_id: account.id }, body })
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault() // Stop the browser from reloading the page.
    const typed = new FormData(event.currentTarget)
    const text = (field: string) => String(typed.get(field) ?? '')

    setSaving(true)
    setProblem('')
    const { data, error } = await (isTransfer ? sendTransfer(text) : sendMovement(text))
    setSaving(false)

    // If the app crashes, the answer is plain text instead of an object.
    const answer = typeof error === 'object' ? error : {}
    if (data) {
      onSaved()
    } else if ('errors' in answer) {
      setErrors(answer.errors)
    } else {
      setErrors({})
      // The backend sends a text when the account or movement was deleted in the meantime.
      setProblem(
        'text' in answer
          ? answer.text
          : `Could not save the ${word}. Check that MoneyBriz is running, then try again.`,
      )
    }
  }

  return (
    <form ref={form} onSubmit={save} noValidate className="grid gap-5">
      {movement && locked ? (
        <LockedMovement account={account} movement={movement} errors={errors} />
      ) : (
        <>
          <fieldset className="grid gap-2" aria-describedby="direction-error">
            <legend className="mb-2 text-sm font-medium">Direction</legend>
            <div className="flex gap-6">
              <Choice
                name="direction"
                value="money_out"
                label="Money out"
                initial={initialKind}
                onChoose={() => choose('money_out')}
              />
              <Choice
                name="direction"
                value="money_in"
                label="Money in"
                initial={initialKind}
                onChoose={() => choose('money_in')}
              />
              <Choice
                name="direction"
                value="transfer"
                label="Transfer"
                initial={initialKind}
                onChoose={() => choose('transfer')}
              />
            </div>
            <FieldError field="direction" errors={errors} />
          </fieldset>

          {converts && (
            <p role="status" className="text-sm">
              {isTransfer
                ? 'If this transfer was also recorded in the other account, delete that movement there. Otherwise it counts twice.'
                : `It will stay only in ${account.nickname}, and disappear from ${movement.other_side?.nickname}.`}
            </p>
          )}

          <div className="grid gap-2">
            <Label htmlFor="date">Date</Label>
            <DateField
              id="date"
              name="date"
              initial={movement?.date}
              yearsAhead={5}
              {...describe('date', errors)}
            />
            <p id="date-help" className="text-sm text-muted-foreground">
              {isTransfer
                ? `After the opening dates of both accounts. This one opened on ${account.opening_date}.`
                : `After the opening date, ${account.opening_date}. That day is already in the opening balance.`}{' '}
              A future {word} counts from its date.
            </p>
            <FieldError field="date" errors={errors} />
          </div>

          <div className="grid gap-2">
            <Label htmlFor="amount">Amount</Label>
            <Input
              id="amount"
              name="amount"
              autoComplete="off"
              defaultValue={movement?.amount}
              {...describe('amount', errors)}
            />
            <p id="amount-help" className="text-sm text-muted-foreground">
              In {account.currency}, without a sign. Example: 150.000,50
            </p>
            <FieldError field="amount" errors={errors} />
          </div>
        </>
      )}

      {isTransfer && !locked && (
        <TransferFields
          account={account}
          accounts={accounts}
          movement={movement}
          errors={errors}
        />
      )}
      {!isTransfer && (
        <MovementFields
          direction={kind}
          category={category}
          onCategory={setCategory}
          options={options}
          movement={movement}
          errors={errors}
        />
      )}

      <div className="grid gap-2">
        <Label htmlFor="note">Note (optional)</Label>
        <Input
          id="note"
          name="note"
          autoComplete="off"
          defaultValue={movement?.note}
          {...describe('note', errors)}
        />
        <FieldError field="note" errors={errors} />
      </div>

      {problem && (
        <p role="alert" className="text-sm text-destructive">
          {problem}
        </p>
      )}
      <Button type="submit" disabled={saving}>
        {saving ? 'Saving…' : movement ? 'Save changes' : `Save ${word}`}
      </Button>
    </form>
  )
}
