import { useState, type ComponentProps } from 'react'
import { CalendarIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Calendar } from '@/components/ui/calendar'
import { Input } from '@/components/ui/input'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'

// Day first on every computer: 28/12/2026.
function toText(date: Date) {
  const day = String(date.getDate()).padStart(2, '0')
  const month = String(date.getMonth() + 1).padStart(2, '0')
  return `${day}/${month}/${date.getFullYear()}`
}

// Only tells the calendar where to open. The backend decides if the date is valid.
function toDate(text: string) {
  const parts = text.trim().match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/)
  if (!parts) return undefined

  const [day, month, year] = parts.slice(1).map(Number)
  const date = new Date(year, month - 1, day)
  // JavaScript turns 30/02 into 2 March, so check that the month is still the same.
  return date.getMonth() === month - 1 ? date : undefined
}

type Props = ComponentProps<typeof Input> & { initial?: string; yearsAhead?: number }

// Takes the same props as Input, and adds a button that opens a calendar. Starts with today, unless
// it gets an initial date. The calendar ends this year, or yearsAhead years later.
export default function DateField({ initial, yearsAhead = 0, ...props }: Props) {
  const [text, setText] = useState(() => initial ?? toText(new Date()))
  const [open, setOpen] = useState(false)
  const date = toDate(text)

  function pick(day: Date) {
    setText(toText(day))
    setOpen(false)
  }

  // Start on the chosen day, so the arrow keys work at once. Without this, focus goes to "previous month".
  function focusDay(event: Event) {
    event.preventDefault()
    const calendar = event.currentTarget as HTMLElement
    calendar.querySelector<HTMLElement>('[role="grid"] [tabindex="0"]')?.focus()
  }

  return (
    <div className="flex gap-2">
      <Input
        {...props}
        autoComplete="off"
        value={text}
        onChange={(event) => setText(event.target.value)}
      />
      <Popover open={open} onOpenChange={setOpen}>
        <PopoverTrigger asChild>
          <Button type="button" variant="outline" size="icon" aria-label="Open calendar">
            <CalendarIcon />
          </Button>
        </PopoverTrigger>
        <PopoverContent
          aria-label="Calendar"
          align="end"
          className="w-auto p-0"
          onOpenAutoFocus={focusDay}
        >
          <Calendar
            mode="single"
            required
            captionLayout="dropdown"
            weekStartsOn={0} // Sunday
            selected={date}
            defaultMonth={date}
            endMonth={new Date(new Date().getFullYear() + yearsAhead, 11)}
            onSelect={pick}
          />
        </PopoverContent>
      </Popover>
    </div>
  )
}
