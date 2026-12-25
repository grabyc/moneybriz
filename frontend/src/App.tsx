import { useEffect, useState } from 'react'
import { getMessage } from '@/client'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export default function App() {
  // State: values React remembers. Changing one redraws the component.
  const [text, setText] = useState('Loading…')
  const [failed, setFailed] = useState(false)

  // Effect: runs after the page is drawn. The empty list means "only once".
  useEffect(() => {
    getMessage({ throwOnError: true })
      .then((response) => setText(response.data.text))
      .catch(() => setFailed(true))
  }, [])

  return (
    <main className="mx-auto max-w-md p-6">
      <Card>
        <CardHeader>
          <CardTitle>MoneyBriz</CardTitle>
        </CardHeader>
        <CardContent>
          {failed ? <p role="alert">Could not reach the MoneyBriz API.</p> : <p>{text}</p>}
        </CardContent>
      </Card>
    </main>
  )
}
