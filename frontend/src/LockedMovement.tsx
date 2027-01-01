import FieldError from './FieldError'
import type { AccountView, MovementView } from '@/client'

type Props = {
  account: AccountView
  movement: MovementView
  errors: Record<string, string>
}

// What the bank confirmed: shown as text, and sent through hidden inputs. Works as in AccountForm.
export default function LockedMovement({ account, movement, errors }: Props) {
  const { direction, date, amount, other_side: other } = movement
  const goesOut = direction === 'money_out'

  let title = 'Direction, date and amount'
  let summary = goesOut ? 'Money out' : 'Money in'
  let reason = 'while the movement is reconciled. Untick it in the list first.'
  let values: Record<string, string> = { direction, date, amount }

  if (other) {
    const here = { id: account.id, nickname: account.nickname, reconciled: movement.reconciled }
    const there = { ...other, id: other.account_id }
    const [from, to] = goesOut ? [here, there] : [there, here]
    const where = [from, to].filter((side) => side.reconciled).map((side) => side.nickname)
    title = 'Accounts, date and amount'
    summary = `From ${from.nickname} to ${to.nickname}`
    reason = `while the transfer is reconciled in ${where.join(' and ')}. Untick it there first.`
    values = { from_account: String(from.id), to_account: String(to.id), date, amount }
  }

  return (
    <div className="grid gap-2 text-sm">
      <p className="font-medium">{title}</p>
      <p className="wrap-anywhere">
        {summary}, {date}, {amount}
      </p>
      <p className="text-muted-foreground">These can't change {reason}</p>
      <div>
        {Object.entries(values).map(([field, value]) => (
          <div key={field}>
            <input type="hidden" name={field} value={value} />
            <FieldError field={field} errors={errors} />
          </div>
        ))}
      </div>
    </div>
  )
}
