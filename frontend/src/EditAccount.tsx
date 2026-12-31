import { useRef, useState } from 'react'
import AccountForm from './AccountForm'
import DeleteQuestion from './DeleteQuestion'
import { deleteAccount, type AccountView } from '@/client'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'

type Props = { account: AccountView; onSaved: () => void; onDeleted: () => void }

// The Edit button of one row, and the dialog it opens.
export default function EditAccount({ account, onSaved, onDeleted }: Props) {
  const [open, setOpen] = useState(false)
  const deleted = useRef(false)

  function saved() {
    setOpen(false)
    onSaved()
  }

  function accountDeleted() {
    deleted.current = true
    setOpen(false)
  }

  // Runs once the dialog has fully closed. Normally the focus goes back to the Edit button. After a
  // deletion that button is about to disappear, so the page decides where the focus goes.
  function closed(event: Event) {
    if (!deleted.current) return
    event.preventDefault()
    onDeleted()
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="outline" size="sm" aria-label={`Edit ${account.nickname}`}>
          Edit
        </Button>
      </DialogTrigger>
      <DialogContent
        className="max-h-[calc(100dvh-2rem)] overflow-y-auto"
        onCloseAutoFocus={closed}
      >
        <DialogHeader>
          <DialogTitle>Edit account</DialogTitle>
          <DialogDescription>Change any detail, or delete the account.</DialogDescription>
        </DialogHeader>
        <AccountForm account={account} onSaved={saved} />
        <DeleteQuestion
          kind="account"
          name={account.nickname}
          remove={() => deleteAccount({ path: { account_id: account.id } })}
          onDeleted={accountDeleted}
        />
      </DialogContent>
    </Dialog>
  )
}
