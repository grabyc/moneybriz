import { useEffect, useRef, useState } from 'react'
import Balance from './Balance'
import MovementForm from './MovementForm'
import MovementList from './MovementList'
import { TYPE_NAMES } from './typeNames'
import {
  getAccount,
  getMovementOptions,
  type AccountPage as AccountPageData,
  type MovementOptions,
} from '@/client'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'

const NOT_LOADED =
  'Could not load the account. Check that MoneyBriz is running, then reload the page.'

// One account: its balance, what is upcoming, and its movements.
export default function AccountPage({ id }: { id: number }) {
  const [page, setPage] = useState<AccountPageData | null>(null)
  const [options, setOptions] = useState<MovementOptions | null>(null)
  const [problem, setProblem] = useState('')
  const [formOpen, setFormOpen] = useState(false)
  const addButton = useRef<HTMLButtonElement>(null)

  async function load() {
    // Both at the same time, so a form never opens without its categories.
    const [account, choices] = await Promise.all([
      getAccount({ path: { account_id: id } }),
      getMovementOptions(),
    ])
    if (account.data && choices.data) {
      setPage(account.data)
      setOptions(choices.data)
      setProblem('')
    } else if (typeof account.error === 'object' && 'text' in account.error) {
      // The backend sends a text when the account was deleted, maybe in another tab.
      setPage(null)
      setProblem(account.error.text)
    } else {
      setProblem(NOT_LOADED)
    }
  }

  useEffect(() => {
    load()
  }, [])

  function movementAdded() {
    setFormOpen(false)
    load()
  }

  async function movementDeleted() {
    await load()
    // The Edit button that had the focus is gone, so keyboard users continue from here.
    addButton.current?.focus()
  }

  return (
    <>
      <nav>
        <a href="#/" className="text-sm underline underline-offset-4">
          All accounts
        </a>
      </nav>

      {problem && <p role="alert">{problem}</p>}
      {!problem && !page && <p>Loading…</p>}
      {page && options && (
        <>
          <header className="flex flex-wrap items-start justify-between gap-4">
            <div className="min-w-0">
              <h1 className="text-2xl font-semibold wrap-anywhere">{page.account.nickname}</h1>
              <p className="text-sm text-muted-foreground">
                {TYPE_NAMES[page.account.type]}, {page.account.currency}
              </p>
            </div>
            <Dialog open={formOpen} onOpenChange={setFormOpen}>
              <DialogTrigger asChild>
                <Button ref={addButton}>Add movement</Button>
              </DialogTrigger>
              <DialogContent className="max-h-[calc(100dvh-2rem)] overflow-y-auto">
                <DialogHeader>
                  <DialogTitle>Add movement</DialogTitle>
                  <DialogDescription>
                    Money going out of or into {page.account.nickname}.
                  </DialogDescription>
                </DialogHeader>
                <MovementForm
                  account={page.account}
                  accounts={page.transfer_accounts}
                  options={options}
                  onSaved={movementAdded}
                />
              </DialogContent>
            </Dialog>
          </header>

          {/* dl, dt and dd: a list of names and their values. */}
          <dl className="flex flex-wrap gap-x-12 gap-y-4">
            <div>
              <dt className="text-sm text-muted-foreground">Current balance</dt>
              <dd className="text-2xl font-semibold">
                <Balance
                  amount={page.account.current_balance.amount}
                  isDebt={page.account.current_balance.is_debt}
                  meaning={page.account.current_balance.meaning}
                />
              </dd>
            </div>
            <div>
              <dt className="text-sm text-muted-foreground">
                Opening balance, {page.account.opening_date}
              </dt>
              <dd className="text-2xl">
                <Balance
                  amount={page.account.opening_balance}
                  isDebt={page.account.is_debt}
                  meaning={page.account.balance_meaning}
                />
              </dd>
            </div>
          </dl>

          {page.account.movement_count === 0 && <p>No movements yet. Add the first one.</p>}
          <MovementList
            title="Upcoming"
            movements={page.upcoming}
            account={page.account}
            accounts={page.transfer_accounts}
            options={options}
            onSaved={load}
            onDeleted={movementDeleted}
          />
          <MovementList
            title="Movements"
            reconcilable
            movements={page.movements}
            account={page.account}
            accounts={page.transfer_accounts}
            options={options}
            onSaved={load}
            onDeleted={movementDeleted}
          />
        </>
      )}
    </>
  )
}
