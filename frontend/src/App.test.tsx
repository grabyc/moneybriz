import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from './App'
import {
  createAccount,
  deleteAccount,
  listAccounts,
  updateAccount,
  type AccountView,
  type CurrencyTotal,
} from '@/client'

// Replace the generated client with a stand-in, so these tests need no server.
vi.mock('@/client', () => ({
  createAccount: vi.fn(),
  deleteAccount: vi.fn(),
  listAccounts: vi.fn(),
  updateAccount: vi.fn(),
}))

const bank: AccountView = {
  id: 1,
  nickname: 'Main bank',
  type: 'savings',
  currency: 'ARS',
  opening_balance: '150.000,50',
  typed_balance: '150.000,50',
  is_debt: false,
  balance_meaning: 'available',
  opening_date: '01/12/2026',
  // Different from the opening balance, so a test notices if the wrong one is shown.
  current_balance: { amount: '120.000,00', is_debt: false, meaning: 'available' },
  movement_count: 0,
}
const visa: AccountView = {
  ...bank,
  id: 2,
  nickname: 'Visa USD',
  type: 'credit_card',
  currency: 'USD',
  opening_balance: '-80,00',
  typed_balance: '80,00',
  is_debt: true,
  balance_meaning: 'owed',
  current_balance: { amount: '-95,00', is_debt: true, meaning: 'owed' },
}

// Deliberately not the sum of the accounts above: the page must show what the API sends.
const totals: CurrencyTotal[] = [
  { currency: 'ARS', total: { amount: '34.000,00', is_debt: false, meaning: 'available' } },
  { currency: 'USD', total: { amount: '-61,00', is_debt: true, meaning: 'owed' } },
]

function listReturns(...accounts: AccountView[]) {
  const used = totals.filter((t) => accounts.some((account) => account.currency === t.currency))
  vi.mocked(listAccounts).mockResolvedValue({ data: { accounts, totals: used } } as never)
}

function savingFailsWith(error: object) {
  vi.mocked(createAccount).mockResolvedValue({ error } as never)
}

async function openForm() {
  fireEvent.click(await screen.findByRole('button', { name: 'Add account' }))
  return within(await screen.findByRole('dialog'))
}

beforeEach(() => listReturns())
afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.resetAllMocks()
})

test('shows a loading message until the API answers', () => {
  vi.mocked(listAccounts).mockReturnValue(new Promise(() => {}) as never)
  render(<App />)
  expect(screen.getByText('Loading…')).toBeTruthy()
})

test('shows an error when the accounts cannot be loaded', async () => {
  vi.mocked(listAccounts).mockResolvedValue({ error: new Error('offline') } as never)
  render(<App />)
  expect((await screen.findByRole('alert')).textContent).toBe(
    'Could not load the accounts. Check that MoneyBriz is running, then reload the page.',
  )
})

test('invites to create the first account when there are none', async () => {
  render(<App />)
  expect(await screen.findByText('No accounts yet. Add your first one to start.')).toBeTruthy()
  expect(screen.getByRole('button', { name: 'Add account' })).toBeTruthy()
  expect(screen.queryByRole('table')).toBeNull()
})

test('groups the accounts under a heading per currency', async () => {
  listReturns(bank, visa)
  render(<App />)

  const ars = within(await screen.findByRole('region', { name: 'ARS' }))
  const usd = within(screen.getByRole('region', { name: 'USD' }))
  for (const text of ['Main bank', 'Savings', 'Current balance', '120.000,00']) {
    expect(ars.getByText(text)).toBeTruthy()
  }
  // The opening balance and its date are on the account's own page.
  expect(ars.queryByText('150.000,50')).toBeNull()
  expect(ars.queryByText('Visa USD')).toBeNull()
  expect(usd.getByText('Credit card')).toBeTruthy()
})

test('leaves out a currency without accounts', async () => {
  listReturns(bank)
  render(<App />)
  await screen.findByRole('region', { name: 'ARS' })
  expect(screen.queryByRole('region', { name: 'USD' })).toBeNull()
})

test('shows debt in red with its minus sign and announces the meaning to screen readers only', async () => {
  listReturns(bank, visa)
  render(<App />)

  const debt = (await screen.findByText('-95,00')).parentElement!
  const available = screen.getByText('120.000,00').parentElement!
  expect(debt.className).toContain('text-red-700')
  expect(available.className).not.toContain('text-red-700')
  expect(within(debt).getByText('owed').className).toBe('sr-only')
  expect(within(available).getByText('available').className).toBe('sr-only')
})

test('ends each table with the total the API sends for that currency', async () => {
  listReturns(bank, visa)
  render(<App />)

  for (const [currency, amount, meaning] of [
    ['ARS', '34.000,00', 'available'],
    ['USD', '-61,00', 'owed'],
  ]) {
    const table = await screen.findByRole('region', { name: currency })
    const last = within(table).getAllByRole('row').at(-1)!
    expect(within(last).getByRole('rowheader').textContent).toBe('Total')
    const total = within(last).getByText(amount).parentElement!
    expect(total.className.includes('text-red-700')).toBe(meaning === 'owed')
    expect(within(total).getByText(meaning).className).toBe('sr-only')
  }
})

test('shows a new total after deleting an account', async () => {
  listReturns(bank, { ...visa, currency: 'ARS' })
  vi.mocked(deleteAccount).mockResolvedValue({} as never)
  render(<App />)
  expect(await screen.findByText('34.000,00')).toBeTruthy()

  vi.mocked(listAccounts).mockResolvedValue({
    data: {
      accounts: [bank],
      totals: [{ currency: 'ARS', total: { ...totals[0].total, amount: '120.000,01' } }],
    },
  } as never)
  fireEvent.click(screen.getByRole('button', { name: 'Edit Visa USD' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Delete account' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Delete' }))

  expect(await screen.findByText('120.000,01')).toBeTruthy()
  expect(screen.queryByText('34.000,00')).toBeNull()
})

test('starts the form with today and nothing preselected', async () => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date(2026, 11, 5, 23, 30) })
  render(<App />)
  const form = await openForm()

  expect((form.getByLabelText('Opening date') as HTMLInputElement).value).toBe('05/12/2026')
  for (const radio of form.getAllByRole('radio')) {
    expect((radio as HTMLInputElement).checked).toBe(false)
  }
  expect(form.getByText('The balance at the end of this day.')).toBeTruthy()
})

test('opens the calendar on the typed date and fills in the day that is picked', async () => {
  render(<App />)
  const form = await openForm()
  const date = form.getByLabelText('Opening date') as HTMLInputElement
  fireEvent.change(date, { target: { value: '5/11/2026' } })
  fireEvent.click(form.getByRole('button', { name: 'Open calendar' }))

  const calendar = within(await screen.findByRole('dialog', { name: 'Calendar' }))
  expect(calendar.getByRole('grid', { name: 'November 2026' })).toBeTruthy()
  expect(calendar.getByRole('button', { name: /November 5th, 2026, selected/ })).toBeTruthy()
  // The first column is Sunday: 1 November 2026 was one.
  expect(calendar.getAllByRole('gridcell')[0].textContent).toBe('1')

  fireEvent.click(calendar.getByRole('button', { name: /November 4th, 2026/ }))
  expect(date.value).toBe('04/11/2026')
  await waitFor(() => expect(screen.queryByRole('dialog', { name: 'Calendar' })).toBeNull())
})

test.each(['', 'abc', '30/02/2026', '12/28/2026', '28/12/26'])(
  'opens the calendar on today when the date is "%s"',
  async (typed) => {
    vi.useFakeTimers({ toFake: ['Date'], now: new Date(2026, 11, 5) })
    render(<App />)
    const form = await openForm()
    fireEvent.change(form.getByLabelText('Opening date'), { target: { value: typed } })
    fireEvent.click(form.getByRole('button', { name: 'Open calendar' }))

    const calendar = within(await screen.findByRole('dialog', { name: 'Calendar' }))
    expect(calendar.getByRole('grid', { name: 'December 2026' })).toBeTruthy()
    expect(calendar.queryByRole('button', { name: /selected/ })).toBeNull()
  },
)

test('changes the balance help with the account type', async () => {
  render(<App />)
  const form = await openForm()
  expect(form.getByText(/Example: 150\.000,50/)).toBeTruthy()

  fireEvent.click(form.getByLabelText('Savings'))
  expect(form.getByText(/Money in the account\. Start with - if it is overdrawn\./)).toBeTruthy()

  fireEvent.click(form.getByLabelText('Credit card'))
  expect(
    form.getByText(
      /Amount you owe, without installments still to come\. Start with - if the bank owes you\. The list shows what you owe with a minus sign\./,
    ),
  ).toBeTruthy()
  expect(form.getByText(/Example: 150\.000,50/)).toBeTruthy()
})

test('sends exactly what the user typed, then closes and shows the new account', async () => {
  vi.mocked(createAccount).mockResolvedValue({ data: bank } as never)
  render(<App />)
  const form = await openForm()

  fireEvent.change(form.getByLabelText('Nickname'), { target: { value: ' Main bank ' } })
  fireEvent.click(form.getByLabelText('Savings'))
  fireEvent.click(form.getByLabelText('ARS'))
  fireEvent.change(form.getByLabelText('Opening balance'), { target: { value: '150.000,50' } })
  fireEvent.change(form.getByLabelText('Opening date'), { target: { value: '01/12/2026' } })
  listReturns(bank)
  fireEvent.click(form.getByRole('button', { name: 'Save account' }))

  expect(await screen.findByText('Main bank')).toBeTruthy()
  expect(screen.queryByRole('dialog')).toBeNull()
  expect(createAccount).toHaveBeenCalledWith({
    body: {
      nickname: ' Main bank ',
      type: 'savings',
      currency: 'ARS',
      opening_balance: '150.000,50',
      opening_date: '01/12/2026',
    },
  })
})

test('shows every error next to its field, keeps the input and focuses the first one', async () => {
  savingFailsWith({
    errors: { opening_balance: 'Bad balance.', currency: 'Bad currency.', type: 'Bad type.' },
  })
  render(<App />)
  const form = await openForm()
  const nickname = form.getByLabelText('Nickname') as HTMLInputElement
  const balance = form.getByLabelText('Opening balance') as HTMLInputElement
  fireEvent.change(nickname, { target: { value: 'Main bank' } })
  fireEvent.change(balance, { target: { value: 'abc' } })
  fireEvent.click(form.getByRole('button', { name: 'Save account' }))

  const message = await form.findByText('Bad balance.')
  expect(balance.getAttribute('aria-invalid')).toBe('true')
  expect(balance.getAttribute('aria-describedby')).toContain(message.id)
  expect(within(form.getByRole('group', { name: 'Type' })).getByText('Bad type.')).toBeTruthy()
  expect(within(form.getByRole('group', { name: 'Currency' })).getByText('Bad currency.')).toBeTruthy()
  expect([nickname.value, balance.value]).toEqual(['Main bank', 'abc'])
  // Type comes before currency and balance on the screen.
  await waitFor(() => expect(document.activeElement).toBe(form.getByLabelText('Savings')))
})

test('keeps the form open with the input when the app cannot be reached', async () => {
  savingFailsWith(new TypeError('Failed to fetch'))
  render(<App />)
  const form = await openForm()
  const nickname = form.getByLabelText('Nickname') as HTMLInputElement
  fireEvent.change(nickname, { target: { value: 'Main bank' } })
  fireEvent.click(form.getByRole('button', { name: 'Save account' }))

  expect((await form.findByRole('alert')).textContent).toBe(
    'Could not save the account. Check that MoneyBriz is running, then try again.',
  )
  expect(nickname.value).toBe('Main bank')
  expect((form.getByRole('button', { name: 'Save account' }) as HTMLButtonElement).disabled).toBe(false)
})

test('cannot be submitted twice while saving', async () => {
  vi.mocked(createAccount).mockReturnValue(new Promise(() => {}) as never)
  render(<App />)
  const form = await openForm()
  const save = form.getByRole('button', { name: 'Save account' })
  fireEvent.click(save)
  fireEvent.click(await form.findByRole('button', { name: 'Saving…' }))

  expect(createAccount).toHaveBeenCalledTimes(1)
})

// Spec 001a: editing and deleting

const TYPE_NOTICE = 'You changed the type. Check that this amount is still right.'

async function openEdit(nickname: string) {
  fireEvent.click(await screen.findByRole('button', { name: `Edit ${nickname}` }))
  return within(await screen.findByRole('dialog', { name: 'Edit account' }))
}

async function askToDelete(nickname: string) {
  const form = await openEdit(nickname)
  fireEvent.click(form.getByRole('button', { name: 'Delete account' }))
  return within(await screen.findByRole('alertdialog', { name: `Delete ${nickname}?` }))
}

test('fills in the edit form as the account would be typed', async () => {
  listReturns(bank, visa)
  render(<App />)
  const form = await openEdit('Visa USD')
  const value = (label: string) => (form.getByLabelText(label) as HTMLInputElement).value
  const checked = (label: string) => (form.getByLabelText(label) as HTMLInputElement).checked

  expect(value('Nickname')).toBe('Visa USD')
  expect([checked('Savings'), checked('Credit card')]).toEqual([false, true])
  expect([checked('ARS'), checked('USD')]).toEqual([false, true])
  expect(value('Opening balance')).toBe('80,00')
  expect(value('Opening date')).toBe('01/12/2026')
  expect(form.getByText(/Amount you owe/)).toBeTruthy()
})

test('saves the changes, then closes and shows them', async () => {
  listReturns(bank)
  vi.mocked(updateAccount).mockResolvedValue({ data: bank } as never)
  render(<App />)
  const form = await openEdit('Main bank')
  fireEvent.change(form.getByLabelText('Nickname'), { target: { value: 'Bank' } })
  listReturns({ ...bank, nickname: 'Bank' })
  fireEvent.click(form.getByRole('button', { name: 'Save changes' }))

  expect(await screen.findByText('Bank')).toBeTruthy()
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(createAccount).not.toHaveBeenCalled()
  expect(updateAccount).toHaveBeenCalledWith({
    path: { account_id: 1 },
    body: {
      nickname: 'Bank',
      type: 'savings',
      currency: 'ARS',
      opening_balance: '150.000,50',
      opening_date: '01/12/2026',
    },
  })
})

test('asks to check the balance only while the type differs from the saved one', async () => {
  listReturns(bank)
  render(<App />)
  const form = await openEdit('Main bank')
  expect(form.queryByText(TYPE_NOTICE)).toBeNull()

  fireEvent.click(form.getByLabelText('Credit card'))
  expect(form.getByText(TYPE_NOTICE)).toBeTruthy()
  expect((form.getByLabelText('Opening balance') as HTMLInputElement).value).toBe('150.000,50')

  fireEvent.click(form.getByLabelText('Savings'))
  expect(form.queryByText(TYPE_NOTICE)).toBeNull()
})

test('does not show the type notice when adding an account', async () => {
  render(<App />)
  const form = await openForm()
  fireEvent.click(form.getByLabelText('Credit card'))
  expect(form.queryByText(TYPE_NOTICE)).toBeNull()
})

test('discards the changes when the edit dialog is closed', async () => {
  listReturns(bank)
  render(<App />)
  const form = await openEdit('Main bank')
  fireEvent.change(form.getByLabelText('Nickname'), { target: { value: 'Other' } })
  fireEvent.click(form.getByRole('button', { name: 'Close' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())

  const again = await openEdit('Main bank')
  expect((again.getByLabelText('Nickname') as HTMLInputElement).value).toBe('Main bank')
  expect(updateAccount).not.toHaveBeenCalled()
})

test.each([
  [
    'the app cannot be reached',
    new TypeError('Failed to fetch'),
    'Could not save the account. Check that MoneyBriz is running, then try again.',
  ],
  [
    'the app crashes', // The answer is then plain text, not JSON.
    'Internal Server Error',
    'Could not save the account. Check that MoneyBriz is running, then try again.',
  ],
  [
    'the account is gone',
    { text: 'This account no longer exists.' },
    'This account no longer exists.',
  ],
])('keeps the edit form open with a message when %s', async (_, error, message) => {
  listReturns(bank)
  vi.mocked(updateAccount).mockResolvedValue({ error } as never)
  render(<App />)
  const form = await openEdit('Main bank')
  fireEvent.change(form.getByLabelText('Nickname'), { target: { value: 'Other' } })
  fireEvent.click(form.getByRole('button', { name: 'Save changes' }))

  expect((await form.findByRole('alert')).textContent).toBe(message)
  expect((form.getByLabelText('Nickname') as HTMLInputElement).value).toBe('Other')
})

test('shows field errors in the edit form', async () => {
  listReturns(bank)
  vi.mocked(updateAccount).mockResolvedValue({ error: { errors: { nickname: 'Taken.' } } } as never)
  render(<App />)
  const form = await openEdit('Main bank')
  fireEvent.click(form.getByRole('button', { name: 'Save changes' }))
  expect(await form.findByText('Taken.')).toBeTruthy()
})

test('deletes an account only after confirming', async () => {
  listReturns(bank, visa)
  vi.mocked(deleteAccount).mockResolvedValue({ data: {} } as never)
  render(<App />)
  const question = await askToDelete('Main bank')
  expect(question.getByText("This can't be undone.")).toBeTruthy()
  expect(document.activeElement).toBe(question.getByRole('button', { name: 'Cancel' }))
  expect(deleteAccount).not.toHaveBeenCalled()

  listReturns(visa)
  fireEvent.click(question.getByRole('button', { name: 'Delete' }))
  await waitFor(() => expect(screen.queryByText('Main bank')).toBeNull())
  expect(deleteAccount).toHaveBeenCalledWith({ path: { account_id: 1 } })
  expect(screen.getByText('Visa USD')).toBeTruthy()
  expect(screen.queryByRole('alertdialog')).toBeNull()
  expect(screen.queryByRole('dialog')).toBeNull()
})

test('cancelling the deletion changes nothing and goes back to the form', async () => {
  listReturns(bank)
  render(<App />)
  const question = await askToDelete('Main bank')
  fireEvent.click(question.getByRole('button', { name: 'Cancel' }))

  await waitFor(() => expect(screen.queryByRole('alertdialog')).toBeNull())
  expect(screen.getByRole('dialog', { name: 'Edit account' })).toBeTruthy()
  expect(deleteAccount).not.toHaveBeenCalled()
})

test('keeps the question open with a message when deleting fails', async () => {
  listReturns(bank)
  vi.mocked(deleteAccount).mockResolvedValue({ error: new TypeError('Failed to fetch') } as never)
  render(<App />)
  const question = await askToDelete('Main bank')
  fireEvent.click(question.getByRole('button', { name: 'Delete' }))

  expect((await question.findByRole('alert')).textContent).toBe(
    'Could not delete the account. Check that MoneyBriz is running, then try again.',
  )
})

// Spec 002a: accounts with movements

test('shows type and currency as text once there are movements, and still sends them', async () => {
  listReturns({ ...visa, movement_count: 2 })
  vi.mocked(updateAccount).mockResolvedValue({ data: visa } as never)
  render(<App />)
  const form = await openEdit('Visa USD')

  expect(form.queryAllByRole('radio')).toEqual([])
  expect(form.getByText('Credit card, USD')).toBeTruthy()
  expect(form.getByText("These can't change while the account has movements.")).toBeTruthy()
  expect(form.getByText(/Amount you owe/)).toBeTruthy()

  fireEvent.click(form.getByRole('button', { name: 'Save changes' }))
  await waitFor(() => expect(updateAccount).toHaveBeenCalledTimes(1))
  expect(vi.mocked(updateAccount).mock.calls[0][0].body).toMatchObject({
    type: 'credit_card',
    currency: 'USD',
  })
})

test('says why an account with movements cannot be deleted', async () => {
  listReturns({ ...bank, movement_count: 3 })
  const text = 'This account has 3 movements. Delete them first.'
  vi.mocked(deleteAccount).mockResolvedValue({ error: { text } } as never)
  render(<App />)
  const question = await askToDelete('Main bank')
  fireEvent.click(question.getByRole('button', { name: 'Delete' }))

  expect((await question.findByRole('alert')).textContent).toBe(text)
})
