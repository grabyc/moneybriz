import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from './App'
import {
  createMovement,
  createTransfer,
  deleteMovement,
  getAccount,
  getMovementOptions,
  updateMovement,
  updateTransfer,
  type AccountPage,
  type ListedMovement,
} from '@/client'

vi.mock('@/client', () => ({
  createMovement: vi.fn(),
  createTransfer: vi.fn(),
  deleteMovement: vi.fn(),
  getAccount: vi.fn(),
  getMovementOptions: vi.fn(),
  updateMovement: vi.fn(),
  updateTransfer: vi.fn(),
}))

const balance = { amount: '49.999,50', is_debt: false, meaning: 'available' }
const payment: ListedMovement = {
  id: 1,
  direction: 'money_out',
  date: '05/01/2027',
  amount: '50.000,50',
  payee: 'To Visa',
  category: 'Transfer',
  note: 'January',
  reconciled: false,
  other_side: { account_id: 3, nickname: 'Visa', reconciled: false },
  balance,
}
const fromReserve: ListedMovement = {
  ...payment,
  id: 2,
  direction: 'money_in',
  date: '06/01/2027',
  amount: '5.000,00',
  payee: 'From Reserve',
  note: '',
  other_side: { account_id: 2, nickname: 'Reserve', reconciled: false },
}
const groceries: ListedMovement = {
  ...payment,
  id: 3,
  payee: 'Corner shop',
  category: 'Groceries',
  other_side: null,
}
const page: AccountPage = {
  account: {
    id: 1,
    nickname: 'Main bank',
    type: 'savings',
    currency: 'ARS',
    opening_balance: '100.000,00',
    typed_balance: '100.000,00',
    is_debt: false,
    balance_meaning: 'available',
    opening_date: '31/12/2026',
    current_balance: balance,
    movement_count: 3,
  },
  upcoming: [],
  movements: [fromReserve, payment, groceries],
  transfer_accounts: [
    { id: 1, nickname: 'Main bank' },
    { id: 2, nickname: 'Reserve' },
    { id: 3, nickname: 'Visa' },
  ],
}

function pageReturns(changed: AccountPage) {
  vi.mocked(getAccount).mockResolvedValue({ data: changed } as never)
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date(2027, 0, 15) })
  pageReturns(page)
  vi.mocked(getMovementOptions).mockResolvedValue({
    data: { categories: { money_out: ['Groceries'], money_in: ['Salary'] }, payees: [] },
  } as never)
  window.location.hash = '#/accounts/1'
  render(<App />)
})
afterEach(() => {
  cleanup()
  window.location.hash = ''
  vi.useRealTimers()
  vi.resetAllMocks()
})

const type = (field: HTMLElement, value: string) => fireEvent.change(field, { target: { value } })
const valueOf = (field: HTMLElement) => (field as HTMLInputElement).value
const chosen = (field: HTMLElement) => (field as HTMLSelectElement).selectedOptions[0].text
const optionsOf = (field: HTMLElement) =>
  [...(field as HTMLSelectElement).options].map((option) => option.text)

async function openForm() {
  fireEvent.click(await screen.findByRole('button', { name: 'Add movement' }))
  return within(await screen.findByRole('dialog', { name: 'Add movement' }))
}

async function openTransfer() {
  const form = await openForm()
  fireEvent.click(form.getByLabelText('Transfer'))
  return form
}

async function openEdit(name: string, title = 'Edit transfer') {
  fireEvent.click(await screen.findByRole('button', { name: new RegExp(`^Edit ${name}`) }))
  return within(await screen.findByRole('dialog', { name: title }))
}

// Adding

test('replaces payee and category with From and To, and back', async () => {
  const form = await openForm()
  type(form.getByLabelText('Amount'), '50.000,50')
  expect(form.queryByLabelText('From')).toBeNull()

  fireEvent.click(form.getByLabelText('Transfer'))
  expect(form.queryByLabelText('Payee')).toBeNull()
  expect(form.queryByLabelText('Category')).toBeNull()
  expect(chosen(form.getByLabelText('From'))).toBe('Main bank')
  expect(chosen(form.getByLabelText('To'))).toBe('Choose an account')
  expect(optionsOf(form.getByLabelText('To'))).toEqual([
    'Choose an account',
    'Main bank',
    'Reserve',
    'Visa',
  ])
  expect(form.getByText('One of them is always Main bank.')).toBeTruthy()
  expect(form.getByText(/^After the opening dates of both accounts\. This one opened on 31\/12\/2026\./)).toBeTruthy()

  fireEvent.click(form.getByLabelText('Money in'))
  expect(form.queryByLabelText('From')).toBeNull()
  expect(optionsOf(form.getByLabelText('Category'))).toEqual(['Choose a category', 'Salary'])
  expect(valueOf(form.getByLabelText('Amount'))).toBe('50.000,50') // What was typed stays.
})

test('keeps this account on one side', async () => {
  const form = await openTransfer()
  const sides = () => [chosen(form.getByLabelText('From')), chosen(form.getByLabelText('To'))]

  type(form.getByLabelText('To'), '3')
  expect(sides()).toEqual(['Main bank', 'Visa'])
  type(form.getByLabelText('From'), '2')
  expect(sides()).toEqual(['Reserve', 'Main bank'])
  type(form.getByLabelText('From'), '1')
  expect(sides()).toEqual(['Main bank', 'Reserve'])
  type(form.getByLabelText('To'), '1')
  expect(sides()).toEqual(['Reserve', 'Main bank'])
  type(form.getByLabelText('From'), '')
  expect(sides()).toEqual(['Choose an account', 'Main bank'])
})

test('says when there is no other account in this currency', async () => {
  cleanup()
  pageReturns({ ...page, transfer_accounts: page.transfer_accounts.slice(0, 1) })
  render(<App />)
  const form = await openTransfer()

  expect(form.getByText('There is no other account in ARS yet. Add it first.')).toBeTruthy()
  expect(form.queryByText('One of them is always Main bank.')).toBeNull()
})

test('sends the transfer as typed, then closes and loads the page again', async () => {
  vi.mocked(createTransfer).mockResolvedValue({ data: payment } as never)
  const form = await openTransfer()
  type(form.getByLabelText('To'), '3')
  type(form.getByLabelText('Date'), '5/1/2027')
  type(form.getByLabelText('Amount'), '50.000,50')
  type(form.getByLabelText('Note (optional)'), 'January')
  fireEvent.click(form.getByRole('button', { name: 'Save transfer' }))

  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(createTransfer).toHaveBeenCalledWith({
    path: { account_id: 1 },
    body: {
      from_account: '1',
      to_account: '3',
      date: '5/1/2027',
      amount: '50.000,50',
      note: 'January',
    },
  })
  expect(createMovement).not.toHaveBeenCalled()
  expect(getAccount).toHaveBeenCalledTimes(2)
})

test('shows every error next to its field and focuses the first one', async () => {
  vi.mocked(createTransfer).mockResolvedValue({
    error: { errors: { from_account: 'Bad from.', to_account: 'Bad to.', note: 'Bad note.' } },
  } as never)
  const form = await openTransfer()
  fireEvent.click(form.getByRole('button', { name: 'Save transfer' }))

  for (const [label, text] of [
    ['From', 'Bad from.'],
    ['To', 'Bad to.'],
  ]) {
    const message = await form.findByText(text)
    const field = form.getByLabelText(label)
    expect(field.getAttribute('aria-invalid')).toBe('true')
    expect(field.getAttribute('aria-describedby')).toContain(message.id)
  }
  await waitFor(() => expect(document.activeElement).toBe(form.getByLabelText('From')))
})

test('keeps the form open when the app cannot be reached', async () => {
  vi.mocked(createTransfer).mockResolvedValue({ error: new TypeError('Failed') } as never)
  const form = await openTransfer()
  type(form.getByLabelText('To'), '3')
  fireEvent.click(form.getByRole('button', { name: 'Save transfer' }))

  expect((await form.findByRole('alert')).textContent).toBe(
    'Could not save the transfer. Check that MoneyBriz is running, then try again.',
  )
  expect(chosen(form.getByLabelText('To'))).toBe('Visa')
})

// Editing

test.each([
  ['To Visa', 'Main bank', 'Visa', '50.000,50', 1],
  ['From Reserve', 'Reserve', 'Main bank', '5.000,00', 2],
])('fills in the edit form (%s) and saves the change', async (name, from, to, amount, id) => {
  vi.mocked(updateTransfer).mockResolvedValue({ data: payment } as never)
  const form = await openEdit(name)

  expect((form.getByLabelText('Transfer') as HTMLInputElement).checked).toBe(true)
  expect(chosen(form.getByLabelText('From'))).toBe(from)
  expect(chosen(form.getByLabelText('To'))).toBe(to)
  expect(valueOf(form.getByLabelText('Amount'))).toBe(amount)
  expect(form.getByText('Change any detail, or delete the transfer. Both accounts change.')).toBeTruthy()

  type(form.getByLabelText('Amount'), '40.000')
  fireEvent.click(form.getByRole('button', { name: 'Save changes' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(updateTransfer).toHaveBeenCalledTimes(1)
  const { path, body } = vi.mocked(updateTransfer).mock.calls[0][0]
  expect(path).toEqual({ movement_id: id })
  expect(body.amount).toBe('40.000')
  expect([body.from_account, body.to_account]).toEqual(id === 1 ? ['1', '3'] : ['2', '1'])
  expect(updateMovement).not.toHaveBeenCalled()
})

test('turns a movement into a transfer, keeping date, amount and note', async () => {
  vi.mocked(updateTransfer).mockResolvedValue({ data: payment } as never)
  const form = await openEdit('Corner shop', 'Edit movement')
  const note =
    'If this transfer was also recorded in the other account, delete that movement there. Otherwise it counts twice.'
  expect(form.queryByText(note)).toBeNull()

  fireEvent.click(form.getByLabelText('Transfer'))
  expect(form.getByText(note)).toBeTruthy()
  expect(chosen(form.getByLabelText('From'))).toBe('Main bank')
  expect(chosen(form.getByLabelText('To'))).toBe('Choose an account')
  type(form.getByLabelText('To'), '3')
  fireEvent.click(form.getByRole('button', { name: 'Save changes' }))

  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(updateTransfer).toHaveBeenCalledWith({
    path: { movement_id: 3 },
    query: { convert: true },
    body: {
      from_account: '1',
      to_account: '3',
      date: '05/01/2027',
      amount: '50.000,50',
      note: 'January',
    },
  })
  expect(updateMovement).not.toHaveBeenCalled()
})

test('money in fills in To', async () => {
  cleanup()
  pageReturns({ ...page, movements: [{ ...groceries, direction: 'money_in', category: 'Salary' }] })
  render(<App />)
  const form = await openEdit('Corner shop', 'Edit movement')
  fireEvent.click(form.getByLabelText('Transfer'))

  expect(chosen(form.getByLabelText('From'))).toBe('Choose an account')
  expect(chosen(form.getByLabelText('To'))).toBe('Main bank')
})

test('turns a transfer into a movement of this account', async () => {
  vi.mocked(updateMovement).mockResolvedValue({ data: groceries } as never)
  const form = await openEdit('To Visa')
  fireEvent.click(form.getByLabelText('Money out'))

  expect(form.getByText('It will stay only in Main bank, and disappear from Visa.')).toBeTruthy()
  expect(valueOf(form.getByLabelText('Payee'))).toBe('')
  expect(chosen(form.getByLabelText('Category'))).toBe('Choose a category')
  type(form.getByLabelText('Payee'), 'Corner shop')
  type(form.getByLabelText('Category'), 'Groceries')
  fireEvent.click(form.getByRole('button', { name: 'Save changes' }))

  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(updateMovement).toHaveBeenCalledWith({
    path: { movement_id: 1 },
    query: { convert: true },
    body: {
      direction: 'money_out',
      date: '05/01/2027',
      amount: '50.000,50',
      payee: 'Corner shop',
      category: 'Groceries',
      note: 'January',
    },
  })
  expect(updateTransfer).not.toHaveBeenCalled()
})

test('going back to the first choice converts nothing', async () => {
  vi.mocked(updateTransfer).mockResolvedValue({ data: payment } as never)
  const form = await openEdit('To Visa')
  fireEvent.click(form.getByLabelText('Money in'))
  fireEvent.click(form.getByLabelText('Transfer'))

  expect(form.queryByText(/It will stay only in/)).toBeNull()
  expect(chosen(form.getByLabelText('To'))).toBe('Visa')
  fireEvent.click(form.getByRole('button', { name: 'Save changes' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(vi.mocked(updateTransfer).mock.calls[0][0]).not.toHaveProperty('query')
})

test.each([
  ['here', true, false, 'Main bank'],
  ['in the other account', false, true, 'Visa'],
  ['in both', true, true, 'Main bank and Visa'],
])('shows what is locked when it is reconciled %s', async (_, here, there, where) => {
  cleanup()
  const locked = {
    ...payment,
    reconciled: here,
    other_side: { ...payment.other_side!, reconciled: there },
  }
  pageReturns({ ...page, movements: [locked] })
  vi.mocked(updateTransfer).mockResolvedValue({ data: locked } as never)
  render(<App />)
  const form = await openEdit('To Visa')

  expect(form.getByText('Change the note.')).toBeTruthy()
  expect(form.getByText('From Main bank to Visa, 05/01/2027, 50.000,50')).toBeTruthy()
  expect(
    form.getByText(
      `These can't change while the transfer is reconciled in ${where}. Untick it there first.`,
    ),
  ).toBeTruthy()
  for (const label of ['From', 'To', 'Date', 'Amount']) expect(form.queryByLabelText(label)).toBeNull()

  type(form.getByLabelText('Note (optional)'), 'Checked')
  fireEvent.click(form.getByRole('button', { name: 'Save changes' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(updateTransfer).toHaveBeenCalledWith({
    path: { movement_id: 1 },
    body: {
      from_account: '1',
      to_account: '3',
      date: '05/01/2027',
      amount: '50.000,50',
      note: 'Checked',
    },
  })
})

test('says that deleting removes it from both accounts', async () => {
  vi.mocked(deleteMovement).mockResolvedValue({ data: {} } as never)
  const form = await openEdit('From Reserve')
  fireEvent.click(form.getByRole('button', { name: 'Delete transfer' }))
  const question = within(
    await screen.findByRole('alertdialog', {
      name: 'Delete the transfer from Reserve to Main bank, 5.000,00?',
    }),
  )
  expect(
    question.getByText("It will be deleted from both accounts. This can't be undone."),
  ).toBeTruthy()

  fireEvent.click(question.getByRole('button', { name: 'Delete' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(deleteMovement).toHaveBeenCalledWith({ path: { movement_id: 2 } })
  // Wait for the page to load again, so nothing is left running.
  await waitFor(() =>
    expect(document.activeElement).toBe(screen.getByRole('button', { name: 'Add movement' })),
  )
  expect(getAccount).toHaveBeenCalledTimes(2)
})
