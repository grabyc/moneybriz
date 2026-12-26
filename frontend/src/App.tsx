import { useEffect, useState } from 'react'
import AccountForm from './AccountForm'
import AccountList from './AccountList'
import { listAccounts, type AccountView } from '@/client'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'

export default function App() {
  // null means "not loaded yet", which is different from an empty list.
  const [accounts, setAccounts] = useState<AccountView[] | null>(null)
  const [failed, setFailed] = useState(false)
  const [formOpen, setFormOpen] = useState(false)

  async function load() {
    const { data } = await listAccounts()
    setFailed(!data)
    if (data) setAccounts(data)
  }

  useEffect(() => {
    load()
  }, [])

  function accountSaved() {
    setFormOpen(false)
    load()
  }

  return (
    <main className="mx-auto grid max-w-3xl grid-cols-1 gap-6 p-6">
      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">MoneyBriz</h1>
        <Dialog open={formOpen} onOpenChange={setFormOpen}>
          <DialogTrigger asChild>
            <Button>Add account</Button>
          </DialogTrigger>
          <DialogContent className="max-h-[calc(100dvh-2rem)] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Add account</DialogTitle>
              <DialogDescription>A savings account or credit card, in one currency.</DialogDescription>
            </DialogHeader>
            <AccountForm onSaved={accountSaved} />
          </DialogContent>
        </Dialog>
      </header>

      {failed && (
        <p role="alert">
          Could not load the accounts. Check that MoneyBriz is running, then reload the page.
        </p>
      )}
      {!failed && accounts === null && <p>Loading…</p>}
      {accounts?.length === 0 && <p>No accounts yet. Add your first one to start.</p>}
      {accounts && accounts.length > 0 && <AccountList accounts={accounts} />}
    </main>
  )
}
