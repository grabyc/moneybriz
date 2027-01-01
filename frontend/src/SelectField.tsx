import type { ReactNode } from 'react'
import { describe } from './describe'
import FieldError from './FieldError'
import { Label } from '@/components/ui/label'

type Props = {
  name: string
  label: string
  value: string
  onChange: (value: string) => void
  errors: Record<string, string>
  children: ReactNode // The <option> elements written between <SelectField> and </SelectField>.
}

// A list to choose from, with its label and error.
export default function SelectField({ name, label, value, onChange, errors, children }: Props) {
  return (
    <div className="grid gap-2">
      <Label htmlFor={name}>{label}</Label>
      <select
        id={name}
        name={name}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="h-9 w-full rounded-md border border-input bg-transparent px-3 text-base shadow-xs outline-none focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/50 aria-invalid:border-destructive md:text-sm"
        {...describe(name, errors)}
      >
        {children}
      </select>
      <FieldError field={name} errors={errors} />
    </div>
  )
}
