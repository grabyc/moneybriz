import EditAccount from './EditAccount'
import type { AccountView } from '@/client'
import { Card, CardContent, CardHeader } from '@/components/ui/card'

const TYPE_NAMES = { savings: 'Savings', credit_card: 'Credit card' }

type ListProps = { accounts: AccountView[]; onSaved: () => void; onDeleted: () => void }

// The API already sorts the accounts, so this component only splits them by currency.
export default function AccountList(props: ListProps) {
  return (
    <div className="grid grid-cols-1 gap-6">
      <CurrencySection currency="ARS" {...props} />
      <CurrencySection currency="USD" {...props} />
    </div>
  )
}

type SectionProps = ListProps & { currency: 'ARS' | 'USD' }

function CurrencySection({ currency, accounts, onSaved, onDeleted }: SectionProps) {
  const own = accounts.filter((account) => account.currency === currency)
  if (own.length === 0) return null

  return (
    <section aria-labelledby={currency}>
      <Card>
        <CardHeader>
          <h2 id={currency} className="font-semibold">
            {currency}
          </h2>
        </CardHeader>
        {/* relative: keeps the hidden screen-reader text inside the scrolling area. */}
        <CardContent className="relative overflow-x-auto">
          <table className="w-full min-w-xl table-fixed text-sm">
            <thead>
              <tr className="border-b text-left text-muted-foreground">
                <th className="py-2 pr-4 font-medium">Nickname</th>
                <th className="w-28 py-2 pr-4 font-medium">Type</th>
                <th className="w-44 py-2 pr-4 text-right font-medium">Opening balance</th>
                <th className="w-28 py-2 pr-4 font-medium">Since</th>
                <th className="w-16 py-2">
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {own.map((account) => (
                <AccountRow
                  key={account.id}
                  account={account}
                  onSaved={onSaved}
                  onDeleted={onDeleted}
                />
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </section>
  )
}

type RowProps = { account: AccountView; onSaved: () => void; onDeleted: () => void }

function AccountRow({ account, onSaved, onDeleted }: RowProps) {
  const color = account.is_debt ? 'text-red-700' : ''

  return (
    <tr className="border-b last:border-0">
      <td className="py-3 pr-4 break-words">{account.nickname}</td>
      <td className="py-3 pr-4">{TYPE_NAMES[account.type]}</td>
      <td className={`py-3 pr-4 text-right tabular-nums ${color}`}>
        <span>{account.opening_balance}</span>{' '}
        {/* sr-only: hidden on screen, but read aloud by screen readers. */}
        <span className="sr-only">{account.balance_meaning}</span>
      </td>
      <td className="py-3 pr-4 tabular-nums">{account.opening_date}</td>
      <td className="py-2 text-right">
        <EditAccount account={account} onSaved={onSaved} onDeleted={onDeleted} />
      </td>
    </tr>
  )
}
