import { useEffect, useRef, useState, type FormEvent } from 'react'
import Choice from './Choice'
import DateField from './DateField'
import FieldError from './FieldError'
import {
  createMovement,
  updateMovement,
  type AccountView,
  type MovementOptions,
  type MovementView,
} from '@/client'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

// In screen order, so the first wrong field can be found.
const FIELDS = ['direction', 'date', 'amount', 'payee', 'category', 'note']

const NOT_SAVED = 'Could not save the movement. Check that MoneyBriz is running, then try again.'

type Props = {
  account: AccountView
  options: MovementOptions
  movement?: MovementView
  onSaved: () => void
}

// Without a movement, the form adds a new one. With one, it starts filled in and edits it.
export default function MovementForm({ account, options, movement, onSaved }: Props) {
  const [direction, setDirection] = useState(movement?.direction)
  const [category, setCategory] = useState(movement?.category ?? '')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [problem, setProblem] = useState('')
  const [saving, setSaving] = useState(false)
  const form = useRef<HTMLFormElement>(null)

  // When new errors arrive, move to the first wrong field.
  useEffect(() => {
    const first = FIELDS.find((field) => errors[field])
    form.current?.querySelector<HTMLElement>(`[name="${first}"]`)?.focus()
  }, [errors])

  // Each direction has its own categories, so the chosen one no longer applies.
  function chooseDirection(chosen: 'money_out' | 'money_in') {
    setDirection(chosen)
    setCategory('')
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault() // Stop the browser from reloading the page.
    const typed = new FormData(event.currentTarget)
    const text = (field: string) => String(typed.get(field) ?? '')

    setSaving(true)
    setProblem('')
    const body = {
      direction: text('direction'),
      date: text('date'),
      amount: text('amount'),
      payee: text('payee'),
      category: text('category'),
      note: text('note'),
    }
    const { data, error } = movement
      ? await updateMovement({ path: { movement_id: movement.id }, body })
      : await createMovement({ path: { account_id: account.id }, body })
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
      setProblem('text' in answer ? answer.text : NOT_SAVED)
    }
  }

  // Links an input to its help and error, so screen readers announce them together.
  const describe = (field: string) => ({
    'aria-invalid': Boolean(errors[field]),
    'aria-describedby': `${field}-help ${field}-error`,
  })

  return (
    <form ref={form} onSubmit={save} noValidate className="grid gap-5">
      {movement?.reconciled ? (
        <LockedFields movement={movement} errors={errors} />
      ) : (
        <>
          <fieldset className="grid gap-2" aria-describedby="direction-error">
            <legend className="mb-2 text-sm font-medium">Direction</legend>
            <div className="flex gap-6">
              <Choice
                name="direction"
                value="money_out"
                label="Money out"
                initial={movement?.direction}
                onChoose={() => chooseDirection('money_out')}
              />
              <Choice
                name="direction"
                value="money_in"
                label="Money in"
                initial={movement?.direction}
                onChoose={() => chooseDirection('money_in')}
              />
            </div>
            <FieldError field="direction" errors={errors} />
          </fieldset>

          <div className="grid gap-2">
            <Label htmlFor="date">Date</Label>
            <DateField
              id="date"
              name="date"
              initial={movement?.date}
              yearsAhead={5}
              {...describe('date')}
            />
            <p id="date-help" className="text-sm text-muted-foreground">
              After the opening date, {account.opening_date}. That day is already in the opening balance.
              A future movement counts from its date.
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
              {...describe('amount')}
            />
            <p id="amount-help" className="text-sm text-muted-foreground">
              In {account.currency}, without a sign. Example: 150.000,50
            </p>
            <FieldError field="amount" errors={errors} />
          </div>
        </>
      )}

      <div className="grid gap-2">
        <Label htmlFor="payee">Payee</Label>
        <Input
          id="payee"
          name="payee"
          autoComplete="off"
          list="payees"
          defaultValue={movement?.payee}
          {...describe('payee')}
        />
        {/* The browser suggests these while you type, whatever the capitals. */}
        <datalist id="payees">
          {options.payees.map((payee) => (
            <option key={payee} value={payee} />
          ))}
        </datalist>
        <p id="payee-help" className="text-sm text-muted-foreground">
          Who you paid, or who paid you.
        </p>
        <FieldError field="payee" errors={errors} />
      </div>

      <div className="grid gap-2">
        <Label htmlFor="category">Category</Label>
        <select
          id="category"
          name="category"
          value={category}
          onChange={(event) => setCategory(event.target.value)}
          className="h-9 w-full rounded-md border border-input bg-transparent px-3 text-base shadow-xs outline-none focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/50 aria-invalid:border-destructive md:text-sm"
          {...describe('category')}
        >
          <option value="">
            {direction ? 'Choose a category' : 'Choose a direction first'}
          </option>
          {direction &&
            options.categories[direction].map((name) => <option key={name}>{name}</option>)}
        </select>
        <FieldError field="category" errors={errors} />
      </div>

      <div className="grid gap-2">
        <Label htmlFor="note">Note (optional)</Label>
        <Input
          id="note"
          name="note"
          autoComplete="off"
          defaultValue={movement?.note}
          {...describe('note')}
        />
        <FieldError field="note" errors={errors} />
      </div>

      {problem && (
        <p role="alert" className="text-sm text-destructive">
          {problem}
        </p>
      )}
      <Button type="submit" disabled={saving}>
        {saving ? 'Saving…' : movement ? 'Save changes' : 'Save movement'}
      </Button>
    </form>
  )
}

type LockedProps = { movement: MovementView; errors: Record<string, string> }

// What the bank confirmed: shown as text, and sent through hidden inputs. Works as in AccountForm.
function LockedFields({ movement, errors }: LockedProps) {
  const direction = movement.direction === 'money_out' ? 'Money out' : 'Money in'

  return (
    <div className="grid gap-2 text-sm">
      <p className="font-medium">Direction, date and amount</p>
      <p>
        {direction}, {movement.date}, {movement.amount}
      </p>
      <p className="text-muted-foreground">
        These can't change while the movement is reconciled. Untick it in the list first.
      </p>
      <div>
        {(['direction', 'date', 'amount'] as const).map((field) => (
          <div key={field}>
            <input type="hidden" name={field} value={movement[field]} />
            <FieldError field={field} errors={errors} />
          </div>
        ))}
      </div>
    </div>
  )
}
