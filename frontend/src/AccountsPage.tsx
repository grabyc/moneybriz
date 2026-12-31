import { useEffect, useRef, useState } from 'react'
import AccountForm from './AccountForm'
import AccountList from './AccountList'
import { listAccounts, type AccountsOverview } from '@/client'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'

// The start page: every account, and the button to add one.
export default function AccountsPage() {
  // null means "not loaded yet", which is different from an empty list.
  const [overview, setOverview] = useState<AccountsOverview | null>(null)
  const [failed, setFailed] = useState(false)
  const [formOpen, setFormOpen] = useState(false)
  const addButton = useRef<HTMLButtonElement>(null)

  async function load() {
    const { data } = await listAccounts()
    setFailed(!data)
    if (data) setOverview(data)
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
    <>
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
      {!failed && overview === null && <p>Loading…</p>}
      {overview?.accounts.length === 0 && <p>No accounts yet. Add your first one to start.</p>}
      {overview && overview.accounts.length > 0 && (
        <AccountList {...overview} onSaved={load} onDeleted={accountDeleted} />
      )}
    </>
  )
}
