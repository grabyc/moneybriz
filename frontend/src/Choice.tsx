type Props = {
  name: string
  value: string
  label: string
  initial?: string
  onChoose?: (value: string) => void
}

// One option of a group. Options with the same name belong together, and only one can be chosen.
export default function Choice({ name, value, label, initial, onChoose }: Props) {
  return (
    <label className="flex items-center gap-2 text-sm">
      <input
        type="radio"
        name={name}
        value={value}
        defaultChecked={value === initial}
        onChange={() => onChoose?.(value)}
      />
      {label}
    </label>
  )
}
