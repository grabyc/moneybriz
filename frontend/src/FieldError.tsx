type Props = { field: string; errors: Record<string, string> }

// The message under a field. Shows nothing when the field has no error.
export default function FieldError({ field, errors }: Props) {
  if (!errors[field]) return null
  return (
    <p id={`${field}-error`} className="text-sm text-destructive">
      {errors[field]}
    </p>
  )
}
