import { describe } from './describe'
import FieldError from './FieldError'
import SelectField from './SelectField'
import type { MovementOptions, MovementView } from '@/client'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

type Props = {
  direction?: 'money_out' | 'money_in'
  category: string
  onCategory: (category: string) => void
  options: MovementOptions
  movement?: MovementView
  errors: Record<string, string>
}

// The fields that only income and spending have: payee and category.
export default function MovementFields(props: Props) {
  const { direction, category, onCategory, options, movement, errors } = props

  return (
    <>
      <div className="grid gap-2">
        <Label htmlFor="payee">Payee</Label>
        <Input
          id="payee"
          name="payee"
          autoComplete="off"
          list="payees"
          defaultValue={movement?.other_side ? '' : movement?.payee}
          {...describe('payee', errors)}
        />
        {/* The browser suggests these while you type, whatever the capitals. */}
        <datalist id="payees">
          {options.payees.map((payee) => (
            <option key={payee} value={payee} />
          ))}
        </datalist>
        <p id="payee-help" className="text-sm text-muted-foreground">
          Who you paid, or who paid you.
        </p>
        <FieldError field="payee" errors={errors} />
      </div>

      <SelectField
        name="category"
        label="Category"
        value={category}
        onChange={onCategory}
        errors={errors}
      >
        <option value="">{direction ? 'Choose a category' : 'Choose a direction first'}</option>
        {direction &&
          options.categories[direction].map((name) => <option key={name}>{name}</option>)}
      </SelectField>
    </>
  )
}
