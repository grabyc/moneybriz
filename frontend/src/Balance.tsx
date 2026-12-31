type Props = { amount: string; isDebt: boolean; meaning: string }

// An amount as the backend sends it. Money owed is red and already has its minus sign.
export default function Balance({ amount, isDebt, meaning }: Props) {
  return (
    <span className={`tabular-nums ${isDebt ? 'text-red-700' : ''}`}>
      <span>{amount}</span>{' '}
      {/* sr-only: hidden on screen, but read aloud by screen readers. */}
      <span className="sr-only">{meaning}</span>
    </span>
  )
}
