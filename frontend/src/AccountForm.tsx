import { useEffect, useRef, useState, type FormEvent } from 'react'
import Choice from './Choice'
import DateField from './DateField'
import FieldError from './FieldError'
import { TYPE_NAMES } from './typeNames'
import { createAccount, updateAccount, type AccountView } from '@/client'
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

const NOT_SAVED = 'Could not save the account. Check that MoneyBriz is running, then try again.'

type Props = { account?: AccountView; onSaved: () => void }

// Without an account, the form adds a new one. With an account, it starts filled in and edits it.
export default function AccountForm({ account, onSaved }: Props) {
  const [type, setType] = useState<string>(account?.type ?? '')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [problem, setProblem] = useState('')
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
    setProblem('')
    const body = {
      nickname: text('nickname'),
      type: text('type'),
      currency: text('currency'),
      opening_balance: text('opening_balance'),
      opening_date: text('opening_date'),
    }
    const { data, error } = account
      ? await updateAccount({ path: { account_id: account.id }, body })
      : await createAccount({ body })
    setSaving(false)

    // If the app crashes, the answer is plain text instead of an object.
    const answer = typeof error === 'object' ? error : {}
    if (data) {
      onSaved()
    } else if ('errors' in answer) {
      setErrors(answer.errors)
    } else {
      setErrors({})
      // The backend sends a text when the account was deleted in the meantime.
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
      <div className="grid gap-2">
        <Label htmlFor="nickname">Nickname</Label>
        <Input
          id="nickname"
          name="nickname"
          autoComplete="off"
          defaultValue={account?.nickname}
          {...describe('nickname')}
        />
        <FieldError field="nickname" errors={errors} />
      </div>

      {account && account.movement_count > 0 ? (
        <LockedFields account={account} errors={errors} />
      ) : (
        <>
          <fieldset className="grid gap-2" aria-describedby="type-error">
            <legend className="mb-2 text-sm font-medium">Type</legend>
            <div className="flex gap-6">
              <Choice
                name="type"
                value="savings"
                label="Savings"
                initial={account?.type}
                onChoose={setType}
              />
              <Choice
                name="type"
                value="credit_card"
                label="Credit card"
                initial={account?.type}
                onChoose={setType}
              />
            </div>
            <FieldError field="type" errors={errors} />
          </fieldset>

          <fieldset className="grid gap-2" aria-describedby="currency-error">
            <legend className="mb-2 text-sm font-medium">Currency</legend>
            <div className="flex gap-6">
              <Choice name="currency" value="ARS" label="ARS" initial={account?.currency} />
              <Choice name="currency" value="USD" label="USD" initial={account?.currency} />
            </div>
            <FieldError field="currency" errors={errors} />
          </fieldset>
        </>
      )}

      <div className="grid gap-2">
        <Label htmlFor="opening_balance">Opening balance</Label>
        <Input
          id="opening_balance"
          name="opening_balance"
          autoComplete="off"
          defaultValue={account?.typed_balance}
          {...describe('opening_balance')}
        />
        <p id="opening_balance-help" className="text-sm text-muted-foreground">
          {BALANCE_HELP[type]} Example: 150.000,50
        </p>
        {account && type !== account.type && (
          <p role="status" className="text-sm font-medium">
            You changed the type. Check that this amount is still right.
          </p>
        )}
        <FieldError field="opening_balance" errors={errors} />
      </div>

      <div className="grid gap-2">
        <Label htmlFor="opening_date">Opening date</Label>
        <DateField
          id="opening_date"
          name="opening_date"
          initial={account?.opening_date}
          {...describe('opening_date')}
        />
        <p id="opening_date-help" className="text-sm text-muted-foreground">
          The balance at the end of this day.
        </p>
        <FieldError field="opening_date" errors={errors} />
      </div>

      {problem && (
        <p role="alert" className="text-sm text-destructive">
          {problem}
        </p>
      )}
      <Button type="submit" disabled={saving}>
        {saving ? 'Saving…' : account ? 'Save changes' : 'Save account'}
      </Button>
    </form>
  )
}

type LockedProps = { account: AccountView; errors: Record<string, string> }

// Type and currency of an account with movements: shown as text, and sent through hidden inputs.
function LockedFields({ account, errors }: LockedProps) {
  return (
    <div className="grid gap-2 text-sm">
      <p className="font-medium">Type and currency</p>
      <p>
        {TYPE_NAMES[account.type]}, {account.currency}
      </p>
      <p className="text-muted-foreground">
        These can't change while the account has movements.
      </p>
      <input type="hidden" name="type" value={account.type} />
      <input type="hidden" name="currency" value={account.currency} />
      <FieldError field="type" errors={errors} />
      <FieldError field="currency" errors={errors} />
    </div>
  )
}
