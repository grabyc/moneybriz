import { useState } from 'react'
import Balance from './Balance'
import EditMovement from './EditMovement'
import ReconciledBox from './ReconciledBox'
import type { AccountView, ListedMovement, MovementOptions, TransferAccount } from '@/client'
import { Card, CardContent, CardHeader } from '@/components/ui/card'

type Props = {
  title: string
  movements: ListedMovement[]
  account: AccountView
  accounts: TransferAccount[]
  options: MovementOptions
  reconcilable?: boolean // Upcoming movements can't be reconciled, so their table has no checkboxes.
  onSaved: () => Promise<void>
  onDeleted: () => void
}

// A table with a title. The API already sorts the movements and calculates the balance after each
// one. Without any movements, it shows nothing.
export default function MovementList({ title, movements, reconcilable, ...rest }: Props) {
  const [problem, setProblem] = useState('')
  if (movements.length === 0) return null

  return (
    <section aria-labelledby={title}>
      <Card>
        <CardHeader>
          <h2 id={title} className="font-semibold">
            {title}
          </h2>
        </CardHeader>
        {/* sticky: stays in view when the row that was clicked is far down the list. */}
        {problem && (
          <p role="alert" className="sticky top-0 z-10 bg-card px-6 py-2 text-sm text-destructive">
            {problem}
          </p>
        )}
        {/* relative: keeps the hidden screen-reader text inside the scrolling area. */}
        <CardContent className="relative overflow-x-auto">
          <table className="w-full min-w-4xl table-fixed text-sm">
            <thead>
              <tr className="border-b text-left text-muted-foreground">
                <th className="w-26 py-2 pr-4 font-medium">Date</th>
                <th className="py-2 pr-4 font-medium">Payee</th>
                <th className="w-38 py-2 pr-4 text-right font-medium">Money out</th>
                <th className="w-38 py-2 pr-4 text-right font-medium">Money in</th>
                <th className="w-40 py-2 pr-4 text-right font-medium">Balance</th>
                {reconcilable && <th className="w-24 py-2 text-center font-medium">Reconciled</th>}
                {/* Wider without checkboxes, so the columns of both tables line up. */}
                <th className={reconcilable ? 'w-16 py-2' : 'w-40 py-2'}>
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {movements.map((movement) => (
                <tr key={movement.id} className="border-b last:border-0">
                  <td className="py-3 pr-4 tabular-nums">{movement.date}</td>
                  <td className="py-3 pr-4 wrap-anywhere">
                    <div>{movement.payee}</div>
                    <div className="text-muted-foreground">
                      {movement.category}
                      {movement.note && ` · ${movement.note}`}
                    </div>
                  </td>
                  <td className="py-3 pr-4 text-right tabular-nums">
                    {movement.direction === 'money_out' && movement.amount}
                  </td>
                  <td className="py-3 pr-4 text-right tabular-nums">
                    {movement.direction === 'money_in' && movement.amount}
                  </td>
                  <td className="py-3 pr-4 text-right">
                    <Balance
                      amount={movement.balance.amount}
                      isDebt={movement.balance.is_debt}
                      meaning={movement.balance.meaning}
                    />
                  </td>
                  {reconcilable && (
                    <td className="py-3 text-center">
                      <ReconciledBox
                        movement={movement}
                        onSaved={rest.onSaved}
                        onProblem={setProblem}
                      />
                    </td>
                  )}
                  <td className="py-2 text-right">
                    <EditMovement movement={movement} {...rest} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </section>
  )
}
