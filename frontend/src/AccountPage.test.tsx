import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from './App'
import {
  createMovement,
  deleteMovement,
  getAccount,
  getMovementOptions,
  listAccounts,
  setReconciled,
  updateMovement,
  type AccountPage,
  type AccountView,
  type ListedMovement,
} from '@/client'

vi.mock('@/client', () => ({
  createMovement: vi.fn(),
  deleteMovement: vi.fn(),
  getAccount: vi.fn(),
  getMovementOptions: vi.fn(),
  listAccounts: vi.fn(),
  setReconciled: vi.fn(),
  updateMovement: vi.fn(),
}))

const visa: AccountView = {
  id: 7,
  nickname: 'Visa',
  type: 'credit_card',
  currency: 'ARS',
  opening_balance: '-80.000,00',
  typed_balance: '80.000,00',
  is_debt: true,
  balance_meaning: 'owed',
  opening_date: '31/12/2026',
  current_balance: { amount: '-86.000,00', is_debt: true, meaning: 'owed' },
  movement_count: 3,
}
const clothing: ListedMovement = {
  id: 1,
  direction: 'money_out',
  date: '05/01/2027',
  amount: '10.000,00',
  payee: 'Shoe shop',
  category: 'Clothing',
  note: 'First installment',
  reconciled: false,
  balance: { amount: '-90.000,00', is_debt: true, meaning: 'owed' },
}
const refund: ListedMovement = {
  id: 2,
  direction: 'money_in',
  date: '08/01/2027',
  amount: '4.000,00',
  payee: 'Shoe shop',
  category: 'Refund',
  note: '',
  reconciled: true,
  balance: { amount: '-86.000,00', is_debt: true, meaning: 'owed' },
}
const installment: ListedMovement = {
  ...clothing,
  id: 3,
  date: '20/01/2027',
  note: '',
  balance: { amount: '-96.000,00', is_debt: true, meaning: 'owed' },
}
const full: AccountPage = {
  account: visa,
  upcoming: [installment],
  movements: [refund, clothing],
  transfer_accounts: [{ id: 7, nickname: 'Visa' }],
}
const empty: AccountPage = {
  account: { ...visa, movement_count: 0 },
  upcoming: [],
  movements: [],
  transfer_accounts: [{ id: 7, nickname: 'Visa' }],
}

const OFFLINE = new TypeError('Failed to fetch')

function pageReturns(page: AccountPage) {
  vi.mocked(getAccount).mockResolvedValue({ data: page } as never)
}

function open(address: string) {
  window.location.hash = address
  render(<App />)
}

beforeEach(() => {
  pageReturns(full)
  vi.mocked(listAccounts).mockResolvedValue({
    data: { accounts: [visa], totals: [{ currency: 'ARS', total: visa.current_balance }] },
  } as never)
  vi.mocked(getMovementOptions).mockResolvedValue({
    data: {
      categories: { money_out: ['Groceries', 'Clothing'], money_in: ['Salary', 'Refund'] },
      payees: ['Corner shop', 'Shoe shop'],
    },
  } as never)
})
afterEach(() => {
  cleanup()
  window.location.hash = ''
  vi.useRealTimers()
  vi.resetAllMocks()
})

// The page and its address

test('opens an account from the list, and goes back to it', async () => {
  open('')
  const link = await screen.findByRole('link', { name: 'Visa' })
  expect(link.getAttribute('href')).toBe('#/accounts/7')

  fireEvent.click(link)
  expect(await screen.findByRole('heading', { name: 'Visa', level: 1 })).toBeTruthy()
  expect(getAccount).toHaveBeenCalledWith({ path: { account_id: 7 } })
  // The link that had the focus is gone, so keyboard users continue from the new page.
  expect(document.activeElement).toBe(screen.getByRole('main'))

  fireEvent.click(screen.getByRole('link', { name: 'All accounts' }))
  expect(await screen.findByRole('button', { name: 'Add account' })).toBeTruthy()
})

test('opens directly on the account in the address, as after a reload', async () => {
  open('#/accounts/7')
  expect(await screen.findByRole('heading', { name: 'Visa', level: 1 })).toBeTruthy()
  expect(listAccounts).not.toHaveBeenCalled()
})

test('shows the list for an address it does not know', async () => {
  open('#/something/else')
  expect(await screen.findByRole('button', { name: 'Add account' })).toBeTruthy()
})

test('shows the current balance, and the opening one with its date', async () => {
  open('#/accounts/7')
  const current = (await screen.findByText('Current balance')).parentElement!
  const opening = screen.getByText('Opening balance, 31/12/2026').parentElement!

  expect(within(current).getByText('-86.000,00').parentElement!.className).toContain('text-red-700')
  expect(within(current).getByText('owed').className).toBe('sr-only')
  expect(within(opening).getByText('-80.000,00').parentElement!.className).toContain('text-red-700')
  expect(screen.getByText('Credit card, ARS')).toBeTruthy()
})

test('shows upcoming movements apart, and each one in the column for its direction', async () => {
  open('#/accounts/7')
  const upcoming = within(await screen.findByRole('region', { name: 'Upcoming' }))
  const movements = within(screen.getByRole('region', { name: 'Movements' }))
  const cells = (row: HTMLElement) =>
    within(row)
      .getAllByRole('cell')
      .slice(0, 4)
      .map((cell) => cell.textContent)

  expect(upcoming.getAllByRole('row')).toHaveLength(2) // The headings, and one movement.
  expect(cells(upcoming.getAllByRole('row')[1])[0]).toBe('20/01/2027')

  const headings = movements.getAllByRole('columnheader').map((cell) => cell.textContent)
  expect(headings).toEqual(['Date', 'Payee', 'Money out', 'Money in', 'Balance', 'Reconciled', 'Actions'])
  // The backend decides the order, so the page must keep it.
  const [, first, second] = movements.getAllByRole('row')
  expect(cells(first)).toEqual(['08/01/2027', 'Shoe shopRefund', '', '4.000,00'])
  expect(cells(second)).toEqual([
    '05/01/2027',
    'Shoe shopClothing · First installment',
    '10.000,00',
    '',
  ])
})

test('shows the balance after each movement, in both tables', async () => {
  // In favor after the refund, so both colours appear.
  const inFavor = { amount: '1.000,00', is_debt: false, meaning: 'in your favor' }
  pageReturns({ ...full, movements: [{ ...refund, balance: inFavor }, clothing] })
  open('#/accounts/7')

  for (const [title, row, amount, meaning] of [
    ['Upcoming', 1, '-96.000,00', 'owed'],
    ['Movements', 1, '1.000,00', 'in your favor'],
    ['Movements', 2, '-90.000,00', 'owed'],
  ] as const) {
    const table = within(await screen.findByRole('region', { name: title }))
    const cell = within(table.getAllByRole('row')[row]).getAllByRole('cell')[4]
    const balance = within(cell).getByText(amount).parentElement!
    expect(balance.className.includes('text-red-700')).toBe(meaning === 'owed')
    expect(within(balance).getByText(meaning).className).toBe('sr-only')
  }
})

// Reconciling

const box = (name: string) => screen.getByRole('checkbox', { name }) as HTMLInputElement
const REFUND_BOX = 'Reconciled: Shoe shop, 08/01/2027, 4.000,00'
const CLOTHING_BOX = 'Reconciled: Shoe shop, 05/01/2027, 10.000,00'

test('shows which movements are reconciled, but not for upcoming ones', async () => {
  open('#/accounts/7')
  const upcoming = within(await screen.findByRole('region', { name: 'Upcoming' }))

  expect(box(REFUND_BOX).checked).toBe(true)
  expect(box(CLOTHING_BOX).checked).toBe(false)
  expect(upcoming.queryByRole('checkbox')).toBeNull()
  expect(upcoming.queryByRole('columnheader', { name: 'Reconciled' })).toBeNull()
})

test.each([
  [CLOTHING_BOX, 1, true],
  [REFUND_BOX, 2, false],
])('saves the mark with one click (%s)', async (name, id, reconciled) => {
  vi.mocked(setReconciled).mockResolvedValue({ data: {} } as never)
  open('#/accounts/7')
  await screen.findByRole('region', { name: 'Movements' })
  const changed = [refund, clothing].map((m) => (m.id === id ? { ...m, reconciled } : m))
  pageReturns({ ...full, movements: changed })
  fireEvent.click(box(name))

  // It changes at once, without waiting for the answer.
  expect(box(name).checked).toBe(reconciled)
  await waitFor(() => expect(getAccount).toHaveBeenCalledTimes(2))
  expect(setReconciled).toHaveBeenCalledTimes(1)
  expect(setReconciled).toHaveBeenCalledWith({
    path: { movement_id: id },
    body: { reconciled },
  })
  expect(box(name).checked).toBe(reconciled)
})

test.each([
  [{ text: 'This movement no longer exists.' }, 'This movement no longer exists.'],
  [OFFLINE, 'Could not save the mark. Check that MoneyBriz is running, then try again.'],
])('goes back to the saved value with a message when the mark is not saved (%#)', async (error, text) => {
  vi.mocked(setReconciled).mockResolvedValue({ error } as never)
  open('#/accounts/7')
  await screen.findByRole('region', { name: 'Movements' })
  fireEvent.click(box(CLOTHING_BOX))

  expect((await screen.findByRole('alert')).textContent).toBe(text)
  expect(box(CLOTHING_BOX).checked).toBe(false)

  // The message goes away once it works.
  vi.mocked(setReconciled).mockResolvedValue({ data: {} } as never)
  fireEvent.click(box(CLOTHING_BOX))
  await waitFor(() => expect(screen.queryByRole('alert')).toBeNull())
})

test('invites to add the first movement when there are none', async () => {
  pageReturns(empty)
  open('#/accounts/7')
  expect(await screen.findByText('No movements yet. Add the first one.')).toBeTruthy()
  expect(screen.queryByRole('table')).toBeNull()
  expect(screen.queryByRole('region', { name: 'Upcoming' })).toBeNull()
})

test('does not say there are no movements when there is an upcoming one', async () => {
  pageReturns({ ...full, movements: [] })
  open('#/accounts/7')
  await screen.findByRole('region', { name: 'Upcoming' })
  expect(screen.queryByText('No movements yet. Add the first one.')).toBeNull()
})

test('says that an account deleted in another tab no longer exists', async () => {
  const text = 'This account no longer exists.'
  vi.mocked(getAccount).mockResolvedValue({ error: { text } } as never)
  open('#/accounts/7')
  expect((await screen.findByRole('alert')).textContent).toBe(text)
  expect(screen.getByRole('link', { name: 'All accounts' })).toBeTruthy()
  expect(screen.queryByRole('button', { name: 'Add movement' })).toBeNull()
})

test.each([getAccount, getMovementOptions])('shows an error when loading fails (%#)', async (call) => {
  vi.mocked(call).mockResolvedValue({ error: OFFLINE } as never)
  open('#/accounts/7')
  expect((await screen.findByRole('alert')).textContent).toBe(
    'Could not load the account. Check that MoneyBriz is running, then reload the page.',
  )
})

// Adding

async function openForm() {
  fireEvent.click(await screen.findByRole('button', { name: 'Add movement' }))
  return within(await screen.findByRole('dialog', { name: 'Add movement' }))
}

const type = (field: HTMLElement, value: string) => fireEvent.change(field, { target: { value } })
const valueOf = (field: HTMLElement) => (field as HTMLInputElement).value
const optionsOf = (field: HTMLElement) =>
  [...(field as HTMLSelectElement).options].map((option) => option.text)

test('starts the form with today and nothing preselected', async () => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date(2027, 0, 15, 23, 30) })
  open('#/accounts/7')
  const form = await openForm()

  expect(valueOf(form.getByLabelText('Date'))).toBe('15/01/2027')
  for (const radio of form.getAllByRole('radio')) {
    expect((radio as HTMLInputElement).checked).toBe(false)
  }
  expect(valueOf(form.getByLabelText('Category'))).toBe('')
  expect(form.getByText(/After the opening date, 31\/12\/2026\./)).toBeTruthy()
})

test('offers the categories of the direction, and clears the category when it changes', async () => {
  open('#/accounts/7')
  const form = await openForm()
  const category = form.getByLabelText('Category')
  expect(optionsOf(category)).toEqual(['Choose a direction first'])

  fireEvent.click(form.getByLabelText('Money out'))
  expect(optionsOf(category)).toEqual(['Choose a category', 'Groceries', 'Clothing'])
  type(category, 'Clothing')
  expect(valueOf(category)).toBe('Clothing')

  fireEvent.click(form.getByLabelText('Money in'))
  expect(optionsOf(category)).toEqual(['Choose a category', 'Salary', 'Refund'])
  expect(valueOf(category)).toBe('')

  // Going back doesn't bring the old choice back.
  fireEvent.click(form.getByLabelText('Money out'))
  expect(valueOf(category)).toBe('')
})

test('suggests the payees used before', async () => {
  open('#/accounts/7')
  const form = await openForm()
  const payee = form.getByLabelText('Payee') as HTMLInputElement
  expect([...payee.list!.options].map((option) => option.value)).toEqual([
    'Corner shop',
    'Shoe shop',
  ])
})

test('lets the calendar go 5 years ahead', async () => {
  vi.useFakeTimers({ toFake: ['Date'], now: new Date(2027, 0, 15) })
  open('#/accounts/7')
  const form = await openForm()
  fireEvent.click(form.getByRole('button', { name: 'Open calendar' }))

  const calendar = within(await screen.findByRole('dialog', { name: 'Calendar' }))
  const years = optionsOf(calendar.getByRole('combobox', { name: /year/i }))
  expect(years.at(-1)).toBe('2032')
})

test('sends exactly what was typed, then closes and loads the page again', async () => {
  vi.mocked(createMovement).mockResolvedValue({ data: clothing } as never)
  pageReturns(empty)
  open('#/accounts/7')
  const form = await openForm()
  fireEvent.click(form.getByLabelText('Money out'))
  type(form.getByLabelText('Date'), '5/1/2027')
  type(form.getByLabelText('Amount'), '10.000')
  type(form.getByLabelText('Payee'), ' Shoe shop ')
  type(form.getByLabelText('Category'), 'Clothing')
  type(form.getByLabelText('Note (optional)'), 'First installment')
  pageReturns(full)
  fireEvent.click(form.getByRole('button', { name: 'Save movement' }))

  expect(await screen.findByRole('region', { name: 'Movements' })).toBeTruthy()
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(createMovement).toHaveBeenCalledWith({
    path: { account_id: 7 },
    body: {
      direction: 'money_out',
      date: '5/1/2027',
      amount: '10.000',
      payee: ' Shoe shop ',
      category: 'Clothing',
      note: 'First installment',
    },
  })
  // New payees must be suggested the next time.
  expect(getMovementOptions).toHaveBeenCalledTimes(2)
})

test('shows every error next to its field, keeps the input and focuses the first one', async () => {
  vi.mocked(createMovement).mockResolvedValue({
    error: { errors: { category: 'Bad category.', payee: 'Bad payee.', direction: 'Bad direction.' } },
  } as never)
  open('#/accounts/7')
  const form = await openForm()
  type(form.getByLabelText('Amount'), '12,5')
  fireEvent.click(form.getByRole('button', { name: 'Save movement' }))

  for (const [label, text] of [
    ['Payee', 'Bad payee.'],
    ['Category', 'Bad category.'],
  ]) {
    const message = await form.findByText(text)
    const field = form.getByLabelText(label)
    expect(field.getAttribute('aria-invalid')).toBe('true')
    expect(field.getAttribute('aria-describedby')).toContain(message.id)
  }
  const direction = within(form.getByRole('group', { name: 'Direction' }))
  expect(direction.getByText('Bad direction.')).toBeTruthy()
  expect(valueOf(form.getByLabelText('Amount'))).toBe('12,5')
  await waitFor(() => expect(document.activeElement).toBe(form.getByLabelText('Money out')))
})

const NOT_SAVED = 'Could not save the movement. Check that MoneyBriz is running, then try again.'

test.each([
  ['the app cannot be reached', OFFLINE, NOT_SAVED],
  ['the app crashes', 'Internal Server Error', NOT_SAVED],
  [
    'the account is gone',
    { text: 'This account no longer exists.' },
    'This account no longer exists.',
  ],
])('keeps the form open with the input when %s', async (_, error, message) => {
  vi.mocked(createMovement).mockResolvedValue({ error } as never)
  open('#/accounts/7')
  const form = await openForm()
  type(form.getByLabelText('Payee'), 'Corner shop')
  fireEvent.click(form.getByRole('button', { name: 'Save movement' }))

  expect((await form.findByRole('alert')).textContent).toBe(message)
  expect(valueOf(form.getByLabelText('Payee'))).toBe('Corner shop')
})

test('cannot be submitted twice while saving', async () => {
  vi.mocked(createMovement).mockReturnValue(new Promise(() => {}) as never)
  open('#/accounts/7')
  const form = await openForm()
  fireEvent.click(form.getByRole('button', { name: 'Save movement' }))
  fireEvent.click(await form.findByRole('button', { name: 'Saving…' }))
  expect(createMovement).toHaveBeenCalledTimes(1)
})

// Editing and deleting

async function openEdit(name: string) {
  fireEvent.click(await screen.findByRole('button', { name: `Edit ${name}` }))
  return within(await screen.findByRole('dialog', { name: 'Edit movement' }))
}

const CLOTHING = 'Shoe shop, 05/01/2027, 10.000,00'

test('fills in the edit form and saves the change', async () => {
  vi.mocked(updateMovement).mockResolvedValue({ data: clothing } as never)
  open('#/accounts/7')
  const form = await openEdit(CLOTHING)

  expect((form.getByLabelText('Money out') as HTMLInputElement).checked).toBe(true)
  expect(valueOf(form.getByLabelText('Date'))).toBe('05/01/2027')
  expect(valueOf(form.getByLabelText('Amount'))).toBe('10.000,00')
  expect(valueOf(form.getByLabelText('Payee'))).toBe('Shoe shop')
  expect(valueOf(form.getByLabelText('Category'))).toBe('Clothing')
  expect(valueOf(form.getByLabelText('Note (optional)'))).toBe('First installment')

  type(form.getByLabelText('Amount'), '12.000')
  fireEvent.click(form.getByRole('button', { name: 'Save changes' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(createMovement).not.toHaveBeenCalled()
  expect(updateMovement).toHaveBeenCalledWith({
    path: { movement_id: 1 },
    body: {
      direction: 'money_out',
      date: '05/01/2027',
      amount: '12.000',
      payee: 'Shoe shop',
      category: 'Clothing',
      note: 'First installment',
    },
  })
  expect(getAccount).toHaveBeenCalledTimes(2)
})

test('shows the locked fields of a reconciled movement as text, and still sends them', async () => {
  vi.mocked(updateMovement).mockResolvedValue({ data: refund } as never)
  open('#/accounts/7')
  const form = await openEdit('Shoe shop, 08/01/2027, 4.000,00')

  expect(form.getByText('Change the payee, category or note.')).toBeTruthy()
  expect(form.getByText('Money in, 08/01/2027, 4.000,00')).toBeTruthy()
  expect(
    form.getByText("These can't change while the movement is reconciled. Untick it in the list first."),
  ).toBeTruthy()
  expect(form.queryByRole('radio')).toBeNull()
  expect(form.queryByLabelText('Date')).toBeNull()
  expect(form.queryByLabelText('Amount')).toBeNull()
  expect(optionsOf(form.getByLabelText('Category'))).toEqual(['Choose a category', 'Salary', 'Refund'])

  type(form.getByLabelText('Note (optional)'), 'Checked')
  fireEvent.click(form.getByRole('button', { name: 'Save changes' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(updateMovement).toHaveBeenCalledWith({
    path: { movement_id: 2 },
    body: {
      direction: 'money_in',
      date: '08/01/2027',
      amount: '4.000,00',
      payee: 'Shoe shop',
      category: 'Refund',
      note: 'Checked',
    },
  })
})

test('says that a movement deleted in another tab no longer exists', async () => {
  const text = 'This movement no longer exists.'
  vi.mocked(updateMovement).mockResolvedValue({ error: { text } } as never)
  open('#/accounts/7')
  const form = await openEdit(CLOTHING)
  fireEvent.click(form.getByRole('button', { name: 'Save changes' }))
  expect((await form.findByRole('alert')).textContent).toBe(text)
})

test('deletes a movement only after confirming', async () => {
  vi.mocked(deleteMovement).mockResolvedValue({ data: {} } as never)
  open('#/accounts/7')
  const form = await openEdit(CLOTHING)
  fireEvent.click(form.getByRole('button', { name: 'Delete movement' }))
  const question = within(
    await screen.findByRole('alertdialog', { name: 'Delete Shoe shop, 10.000,00?' }),
  )
  expect(document.activeElement).toBe(question.getByRole('button', { name: 'Cancel' }))
  expect(deleteMovement).not.toHaveBeenCalled()

  pageReturns({ ...full, movements: [refund] })
  fireEvent.click(question.getByRole('button', { name: 'Delete' }))
  await waitFor(() => expect(screen.queryByText('05/01/2027')).toBeNull())
  expect(deleteMovement).toHaveBeenCalledWith({ path: { movement_id: 1 } })
  expect(screen.queryByRole('dialog')).toBeNull()
  await waitFor(() =>
    expect(document.activeElement).toBe(screen.getByRole('button', { name: 'Add movement' })),
  )
})

test('keeps the question open with a message when deleting fails', async () => {
  vi.mocked(deleteMovement).mockResolvedValue({ error: OFFLINE } as never)
  open('#/accounts/7')
  const form = await openEdit(CLOTHING)
  fireEvent.click(form.getByRole('button', { name: 'Delete movement' }))
  const question = within(await screen.findByRole('alertdialog'))
  fireEvent.click(question.getByRole('button', { name: 'Delete' }))
  expect((await question.findByRole('alert')).textContent).toBe(
    'Could not delete the movement. Check that MoneyBriz is running, then try again.',
  )
})
