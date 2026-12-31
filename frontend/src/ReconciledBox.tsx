import { useState } from 'react'
import { setReconciled, type MovementView } from '@/client'

const NOT_SAVED = 'Could not save the mark. Check that MoneyBriz is running, then try again.'

type Props = {
  movement: MovementView
  onSaved: () => Promise<void>
  onProblem: (text: string) => void
}

// The checkbox of one movement. It saves as soon as it is clicked.
export default function ReconciledBox({ movement, onSaved, onProblem }: Props) {
  // The new value while it is being saved, so the checkbox changes at once. Otherwise null.
  const [saving, setSaving] = useState<boolean | null>(null)
  const { payee, date, amount } = movement

  async function save(reconciled: boolean) {
    if (saving !== null) return // One change at a time.
    setSaving(reconciled)
    const { data, error } = await setReconciled({
      path: { movement_id: movement.id },
      body: { reconciled },
    })
    if (data) {
      onProblem('')
      await onSaved()
    } else {
      // The backend explains why, for example that the movement was deleted in another tab.
      const text = typeof error === 'object' && 'text' in error ? String(error.text) : NOT_SAVED
      onProblem(text)
    }
    setSaving(null) // Back to the saved value, which is the old one if it failed.
  }

  return (
    <input
      type="checkbox"
      aria-label={`Reconciled: ${payee}, ${date}, ${amount}`}
      checked={saving ?? movement.reconciled}
      aria-busy={saving !== null} // Tells screen readers, and the tests, that it is being saved.
      onChange={(event) => save(event.target.checked)}
      className="size-4 align-middle accent-primary"
    />
  )
}
