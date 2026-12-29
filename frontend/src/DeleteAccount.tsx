import { useState } from 'react'
import { deleteAccount, type AccountView } from '@/client'
import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'

type Props = { account: AccountView; onDeleted: () => void }

// A button that asks before deleting. AlertDialog puts the focus on Cancel, the safe choice.
export default function DeleteAccount({ account, onDeleted }: Props) {
  const [failed, setFailed] = useState(false)
  const [deleting, setDeleting] = useState(false)

  async function confirm() {
    setDeleting(true)
    setFailed(false)
    const { error } = await deleteAccount({ path: { account_id: account.id } })
    setDeleting(false)

    if (error) {
      setFailed(true)
    } else {
      onDeleted()
    }
  }

  return (
    <AlertDialog onOpenChange={() => setFailed(false)}>
      <AlertDialogTrigger asChild>
        <Button variant="outline" className="text-destructive">
          Delete account
        </Button>
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle className="wrap-anywhere">
            Delete {account.nickname}?
          </AlertDialogTitle>
          <AlertDialogDescription>This can't be undone.</AlertDialogDescription>
        </AlertDialogHeader>
        {failed && (
          <p role="alert" className="text-sm text-destructive">
            Could not delete the account. Check that MoneyBriz is running, then try again.
          </p>
        )}
        <AlertDialogFooter>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          {/* A plain Button, because AlertDialogAction would close the question before the answer. */}
          <Button variant="destructive" disabled={deleting} onClick={confirm}>
            Delete
          </Button>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
