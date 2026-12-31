import { useEffect, useRef, useState } from 'react'
import AccountPage from './AccountPage'
import AccountsPage from './AccountsPage'

// Decides which page to show from the end of the address: #/accounts/3 is account 3, and anything
// else is the list. The browser remembers each address, so Back and reload work.
export default function App() {
  const [address, setAddress] = useState(window.location.hash)
  const main = useRef<HTMLElement>(null)

  useEffect(() => {
    function addressChanged() {
      setAddress(window.location.hash)
      // The link that had the focus is gone, so keyboard users continue from the new page.
      main.current?.focus()
    }
    window.addEventListener('hashchange', addressChanged)
    return () => window.removeEventListener('hashchange', addressChanged)
  }, [])

  const id = address.match(/^#\/accounts\/(\d+)$/)?.[1]

  return (
    <main
      ref={main}
      tabIndex={-1} // Lets the code above move the focus here. Tab still skips it.
      className="mx-auto grid max-w-3xl grid-cols-1 gap-6 p-6 outline-none"
    >
      {/* A new key makes React start again, so one account never shows another one's data. */}
      {id ? <AccountPage key={id} id={Number(id)} /> : <AccountsPage />}
    </main>
  )
}
