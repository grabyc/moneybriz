import { useRef, useState } from 'react'
import DeleteQuestion from './DeleteQuestion'
import MovementForm from './MovementForm'
import {
  deleteMovement,
  type AccountView,
  type MovementOptions,
  type MovementView,
  type TransferAccount,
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

type Props = {
  movement: MovementView
  account: AccountView
  accounts: TransferAccount[]
  options: MovementOptions
  onSaved: () => void
  onDeleted: () => void
}

// The Edit button of one movement or transfer, and the dialog it opens. Works like EditAccount.
export default function EditMovement(props: Props) {
  const { movement, account, accounts, options, onSaved, onDeleted } = props
  const [open, setOpen] = useState(false)
  const deleted = useRef(false)
  const { payee, date, amount, reconciled, other_side: other } = movement

  const kind = other ? 'transfer' : 'movement'
  const [from, to] =
    movement.direction === 'money_out'
      ? [account.nickname, other?.nickname]
      : [other?.nickname, account.nickname]
  let help = 'Change any detail, or delete the movement.'
  if (reconciled) help = 'Change the payee, category or note.'
  if (other) help = 'Change any detail, or delete the transfer. Both accounts change.'
  if (other && (reconciled || other.reconciled)) help = 'Change the note.'

  function saved() {
    setOpen(false)
    onSaved()
  }

  function movementDeleted() {
    deleted.current = true
    setOpen(false)
  }

  // After a deletion the Edit button is about to disappear, so the page moves the focus instead.
  function closed(event: Event) {
    if (!deleted.current) return
    event.preventDefault()
    onDeleted()
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="outline" size="sm" aria-label={`Edit ${payee}, ${date}, ${amount}`}>
          Edit
        </Button>
      </DialogTrigger>
      <DialogContent
        className="max-h-[calc(100dvh-2rem)] overflow-y-auto"
        onCloseAutoFocus={closed}
      >
        <DialogHeader>
          <DialogTitle>Edit {kind}</DialogTitle>
          <DialogDescription>{help}</DialogDescription>
        </DialogHeader>
        <MovementForm
          movement={movement}
          account={account}
          accounts={accounts}
          options={options}
          onSaved={saved}
        />
        <DeleteQuestion
          kind={kind}
          name={other ? `the transfer from ${from} to ${to}, ${amount}` : `${payee}, ${amount}`}
          consequence={other && 'It will be deleted from both accounts.'}
          remove={() => deleteMovement({ path: { movement_id: movement.id } })}
          onDeleted={movementDeleted}
        />
      </DialogContent>
    </Dialog>
  )
}
