import { useState } from 'react'
import SelectField from './SelectField'
import type { AccountView, MovementView, TransferAccount } from '@/client'

type Props = {
  account: AccountView
  accounts: TransferAccount[]
  movement?: MovementView
  errors: Record<string, string>
}

// The fields that only transfers have: From and To. This account is always one of them, so the form
// remembers only the other account and which way the money goes. From and To follow from that.
export default function TransferFields({ account, accounts, movement, errors }: Props) {
  const here = String(account.id)
  const [other, setOther] = useState(String(movement?.other_side?.account_id ?? ''))
  const [goesOut, setGoesOut] = useState(movement?.direction !== 'money_in')

  function choose(side: 'from' | 'to', chosen: string) {
    const isThisAccount = chosen === here
    if (!isThisAccount) setOther(chosen)
    setGoesOut((side === 'from') === isThisAccount)
  }

  const choices = (
    <>
      <option value="">Choose an account</option>
      {accounts.map(({ id, nickname }) => (
        <option key={id} value={id}>
          {nickname}
        </option>
      ))}
    </>
  )

  return (
    <>
      <SelectField
        name="from_account"
        label="From"
        value={goesOut ? here : other}
        onChange={(chosen) => choose('from', chosen)}
        errors={errors}
      >
        {choices}
      </SelectField>
      <div className="grid gap-2">
        <SelectField
          name="to_account"
          label="To"
          value={goesOut ? other : here}
          onChange={(chosen) => choose('to', chosen)}
          errors={errors}
        >
          {choices}
        </SelectField>
        {/* One help text for both lists. */}
        <p id="from_account-help" className="text-sm text-muted-foreground">
          {accounts.length > 1
            ? `One of them is always ${account.nickname}.`
            : `There is no other account in ${account.currency} yet. Add it first.`}
        </p>
      </div>
    </>
  )
}
