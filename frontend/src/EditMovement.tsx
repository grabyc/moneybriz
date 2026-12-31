import { useRef, useState } from 'react'
import DeleteQuestion from './DeleteQuestion'
import MovementForm from './MovementForm'
import { deleteMovement, type AccountView, type MovementOptions, type MovementView } from '@/client'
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
  options: MovementOptions
  onSaved: () => void
  onDeleted: () => void
}

// The Edit button of one movement, and the dialog it opens. Works like EditAccount.
export default function EditMovement({ movement, account, options, onSaved, onDeleted }: Props) {
  const [open, setOpen] = useState(false)
  const deleted = useRef(false)
  const { payee, date, amount } = movement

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
          <DialogTitle>Edit movement</DialogTitle>
          <DialogDescription>
            {movement.reconciled
              ? 'Change the payee, category or note.'
              : 'Change any detail, or delete the movement.'}
          </DialogDescription>
        </DialogHeader>
        <MovementForm movement={movement} account={account} options={options} onSaved={saved} />
        <DeleteQuestion
          kind="movement"
          name={`${payee}, ${amount}`}
          remove={() => deleteMovement({ path: { movement_id: movement.id } })}
          onDeleted={movementDeleted}
        />
      </DialogContent>
    </Dialog>
  )
}
