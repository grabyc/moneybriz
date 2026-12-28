import { useEffect, useRef, useState, type FormEvent } from 'react'
import { createAccount } from '@/client'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

// In screen order, so the first wrong field can be found.
const FIELDS = ['nickname', 'type', 'currency', 'opening_balance', 'opening_date']

const BALANCE_HELP: Record<string, string> = {
  savings: 'Money in the account. Start with - if it is overdrawn.',
  credit_card:
    'Amount you owe, without installments still to come. Start with - if the bank owes you. The list shows what you owe with a minus sign.',
}

// Today on this computer, as the date field expects it: 2026-12-01.
function today() {
  const now = new Date()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}

export default function AccountForm({ onSaved }: { onSaved: () => void }) {
  const [type, setType] = useState('')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [failed, setFailed] = useState(false)
  const [saving, setSaving] = useState(false)
  const form = useRef<HTMLFormElement>(null)

  // When new errors arrive, move to the first wrong field.
  useEffect(() => {
    const first = FIELDS.find((field) => errors[field])
    form.current?.querySelector<HTMLInputElement>(`[name="${first}"]`)?.focus()
  }, [errors])

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault() // Stop the browser from reloading the page.
    const typed = new FormData(event.currentTarget)
    const text = (field: string) => String(typed.get(field) ?? '')

    setSaving(true)
    setFailed(false)
    const { data, error } = await createAccount({
      body: {
        nickname: text('nickname'),
        type: text('type'),
        currency: text('currency'),
        opening_balance: text('opening_balance'),
        opening_date: text('opening_date'),
      },
    })
    setSaving(false)

    if (data) {
      onSaved()
    } else if (error && 'errors' in error) {
      setErrors(error.errors)
    } else {
      setErrors({})
      setFailed(true)
    }
  }

  // Links an input to its help and error, so screen readers announce them together.
  const describe = (field: string) => ({
    'aria-invalid': Boolean(errors[field]),
    'aria-describedby': `${field}-help ${field}-error`,
  })

  return (
    <form ref={form} onSubmit={save} noValidate className="grid gap-5">
      <div className="grid gap-2">
        <Label htmlFor="nickname">Nickname</Label>
        <Input id="nickname" name="nickname" autoComplete="off" {...describe('nickname')} />
        <FieldError field="nickname" errors={errors} />
      </div>

      <fieldset className="grid gap-2" aria-describedby="type-error">
        <legend className="mb-2 text-sm font-medium">Type</legend>
        <div className="flex gap-6">
          <Choice name="type" value="savings" label="Savings" onChoose={setType} />
          <Choice name="type" value="credit_card" label="Credit card" onChoose={setType} />
        </div>
        <FieldError field="type" errors={errors} />
      </fieldset>

      <fieldset className="grid gap-2" aria-describedby="currency-error">
        <legend className="mb-2 text-sm font-medium">Currency</legend>
        <div className="flex gap-6">
          <Choice name="currency" value="ARS" label="ARS" />
          <Choice name="currency" value="USD" label="USD" />
        </div>
        <FieldError field="currency" errors={errors} />
      </fieldset>

      <div className="grid gap-2">
        <Label htmlFor="opening_balance">Opening balance</Label>
        <Input
          id="opening_balance"
          name="opening_balance"
          autoComplete="off"
          {...describe('opening_balance')}
        />
        <p id="opening_balance-help" className="text-sm text-muted-foreground">
          {BALANCE_HELP[type]} Example: 150.000,50
        </p>
        <FieldError field="opening_balance" errors={errors} />
      </div>

      <div className="grid gap-2">
        <Label htmlFor="opening_date">Opening date</Label>
        <Input
          id="opening_date"
          name="opening_date"
          type="date"
          defaultValue={today()}
          {...describe('opening_date')}
        />
        <p id="opening_date-help" className="text-sm text-muted-foreground">
          The balance at the end of this day.
        </p>
        <FieldError field="opening_date" errors={errors} />
      </div>

      {failed && (
        <p role="alert" className="text-sm text-destructive">
          Could not save the account. Check that MoneyBriz is running, then try again.
        </p>
      )}
      <Button type="submit" disabled={saving}>
        {saving ? 'Saving…' : 'Save account'}
      </Button>
    </form>
  )
}

type ChoiceProps = {
  name: string
  value: string
  label: string
  onChoose?: (value: string) => void
}

function Choice({ name, value, label, onChoose }: ChoiceProps) {
  return (
    <label className="flex items-center gap-2 text-sm">
      <input type="radio" name={name} value={value} onChange={() => onChoose?.(value)} />
      {label}
    </label>
  )
}

function FieldError({ field, errors }: { field: string; errors: Record<string, string> }) {
  if (!errors[field]) return null
  return (
    <p id={`${field}-error`} className="text-sm text-destructive">
      {errors[field]}
    </p>
  )
}
