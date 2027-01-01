import { useState } from 'react'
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

type Props = {
  kind: 'account' | 'movement' | 'transfer'
  name: string
  consequence?: string | null // What else happens, if anything.
  remove: () => Promise<{ error?: unknown }>
  onDeleted: () => void
}

// A button that asks before deleting. It doesn't know what it deletes: remove does the work. AlertDialog puts the focus on Cancel, the safe choice.
export default function DeleteQuestion({ kind, name, consequence, remove, onDeleted }: Props) {
  const [problem, setProblem] = useState('')
  const [deleting, setDeleting] = useState(false)

  async function confirm() {
    setDeleting(true)
    setProblem('')
    const { error } = await remove()
    setDeleting(false)

    if (!error) {
      onDeleted()
    } else if (typeof error === 'object' && 'text' in error) {
      // The backend explains why, for example that the account has movements.
      setProblem(String(error.text))
    } else {
      setProblem(`Could not delete the ${kind}. Check that MoneyBriz is running, then try again.`)
    }
  }

  return (
    <AlertDialog onOpenChange={() => setProblem('')}>
      <AlertDialogTrigger asChild>
        <Button variant="outline" className="text-destructive">
          Delete {kind}
        </Button>
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle className="wrap-anywhere">
            Delete {name}?
          </AlertDialogTitle>
          <AlertDialogDescription>
            {consequence} This can't be undone.
          </AlertDialogDescription>
        </AlertDialogHeader>
        {problem && (
          <p role="alert" className="text-sm text-destructive">
            {problem}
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
