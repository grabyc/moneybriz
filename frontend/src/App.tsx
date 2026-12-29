import { useEffect, useRef, useState } from 'react'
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
  const addButton = useRef<HTMLButtonElement>(null)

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

  async function accountDeleted() {
    await load()
    // The Edit button that had the focus is gone, so keyboard users continue from here.
    addButton.current?.focus()
  }

  return (
    <main className="mx-auto grid max-w-3xl grid-cols-1 gap-6 p-6">
      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">MoneyBriz</h1>
        <Dialog open={formOpen} onOpenChange={setFormOpen}>
          <DialogTrigger asChild>
            <Button ref={addButton}>Add account</Button>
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
      {accounts && accounts.length > 0 && (
        <AccountList accounts={accounts} onSaved={load} onDeleted={accountDeleted} />
      )}
    </main>
  )
}
