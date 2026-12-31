import Balance from './Balance'
import EditAccount from './EditAccount'
import { TYPE_NAMES } from './typeNames'
import type { AccountView, AccountsOverview, CurrencyTotal } from '@/client'
import { Card, CardContent, CardHeader } from '@/components/ui/card'

type ListProps = AccountsOverview & { onSaved: () => void; onDeleted: () => void }

// The API already sorts the accounts and adds them up. This component only splits them by currency.
export default function AccountList(props: ListProps) {
  return (
    <div className="grid grid-cols-1 gap-6">
      <CurrencySection currency="ARS" {...props} />
      <CurrencySection currency="USD" {...props} />
    </div>
  )
}

type SectionProps = ListProps & { currency: 'ARS' | 'USD' }

function CurrencySection({ currency, accounts, totals, onSaved, onDeleted }: SectionProps) {
  const own = accounts.filter((account) => account.currency === currency)
  if (own.length === 0) return null
  const ownTotal = totals.find((total) => total.currency === currency)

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
          <table className="w-full min-w-md table-fixed text-sm">
            <thead>
              <tr className="border-b text-left text-muted-foreground">
                <th className="py-2 pr-4 font-medium">Nickname</th>
                <th className="w-28 py-2 pr-4 font-medium">Type</th>
                <th className="w-44 py-2 pr-4 text-right font-medium">Current balance</th>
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
            {ownTotal && <TotalRow {...ownTotal} />}
          </table>
        </CardContent>
      </Card>
    </section>
  )
}

// tfoot is the part of a table for totals. th with scope="row" names the row for screen readers.
function TotalRow({ total }: CurrencyTotal) {
  return (
    <tfoot>
      <tr className="border-t font-semibold">
        <th scope="row" colSpan={2} className="py-3 pr-4 text-left font-semibold">
          Total
        </th>
        <td className="py-3 pr-4 text-right">
          <Balance amount={total.amount} isDebt={total.is_debt} meaning={total.meaning} />
        </td>
        <td />
      </tr>
    </tfoot>
  )
}

type RowProps = { account: AccountView; onSaved: () => void; onDeleted: () => void }

function AccountRow({ account, onSaved, onDeleted }: RowProps) {
  return (
    <tr className="border-b last:border-0">
      <td className="py-3 pr-4 break-words">
        <a href={`#/accounts/${account.id}`} className="underline underline-offset-4">
          {account.nickname}
        </a>
      </td>
      <td className="py-3 pr-4">{TYPE_NAMES[account.type]}</td>
      <td className="py-3 pr-4 text-right">
        <Balance
          amount={account.current_balance.amount}
          isDebt={account.current_balance.is_debt}
          meaning={account.current_balance.meaning}
        />
      </td>
      <td className="py-2 text-right">
        <EditAccount account={account} onSaved={onSaved} onDeleted={onDeleted} />
      </td>
    </tr>
  )
}
