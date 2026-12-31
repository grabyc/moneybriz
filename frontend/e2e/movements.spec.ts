import { expect, test } from '@playwright/test'

test('adds, edits and deletes movements with the keyboard', async ({ page, request }) => {
  const created = await request.post('/api/accounts', {
    data: {
      nickname: 'Daily bank',
      type: 'savings',
      currency: 'ARS',
      opening_balance: '100.000',
      opening_date: '01/12/2026',
    },
  })
  expect(created.status()).toBe(201)

  const press = (key: string) => page.keyboard.press(key)
  const balance = page.getByText('Current balance').locator('..')
  // The Balance column: the fifth cell, in the only movement of each table.
  const balanceAfter = (table: string) =>
    page.getByRole('region', { name: table }).getByRole('row').nth(1).getByRole('cell').nth(4)
  const dialog = page.getByRole('dialog', { name: 'Add movement' })
  const add = page.getByRole('button', { name: 'Add movement' })

  // Open the account from the list.
  await page.goto('/')
  await page.getByRole('link', { name: 'Daily bank' }).focus()
  await press('Enter')
  await expect(page.getByRole('heading', { name: 'Daily bank' })).toBeVisible()
  await expect(page.getByText('No movements yet. Add the first one.')).toBeVisible()
  await expect(balance).toContainText('100.000,00')

  // The next Tab stops are the way back and the Add button.
  await press('Tab')
  await expect(page.getByRole('link', { name: 'All accounts' })).toBeFocused()
  await press('Tab')
  await expect(add).toBeFocused()
  await press('Enter')

  // Enter in an empty form shows every error and moves to the first wrong field.
  await expect(dialog.getByLabel('Money out')).toBeFocused()
  await dialog.getByLabel('Amount').press('Enter')
  await expect(dialog.getByText('Choose Money out or Money in.')).toBeVisible()
  await expect(dialog.getByText('Enter the amount.')).toBeVisible()
  await expect(dialog.getByText('Enter a payee.')).toBeVisible()
  await expect(dialog.getByText('Choose a category.')).toBeVisible()
  await expect(dialog.getByLabel('Money out')).toBeFocused()

  // Fill it in without a mouse.
  await press('Space')
  await press('Tab')
  await expect(dialog.getByLabel('Date')).toBeFocused()
  await page.keyboard.type('05/12/2026') // Tab selected the old date, so typing replaces it.
  await press('Tab') // Open calendar
  await press('Tab')
  await page.keyboard.type('20.000,50')
  await press('Tab')
  await page.keyboard.type('Corner shop')
  await press('Tab')
  await page.keyboard.type('Gro') // Typing chooses in a list.
  await expect(dialog.getByLabel('Category')).toHaveValue('Groceries')
  await press('Tab')
  await expect(dialog.getByLabel('Note (optional)')).toBeFocused()
  await page.keyboard.type('Weekly')
  await press('Enter')
  await expect(dialog).toBeHidden()
  await expect(add).toBeFocused()
  await expect(balance).toContainText('79.999,50')
  await expect(balanceAfter('Movements')).toContainText('79.999,50')

  // A future movement is shown apart and doesn't change the balance.
  const accountId = (await created.json()).id
  const nextMonth = new Date()
  nextMonth.setDate(nextMonth.getDate() + 30)
  const future = await request.post(`/api/accounts/${accountId}/movements`, {
    data: {
      direction: 'money_out',
      date: nextMonth.toLocaleDateString('en-GB'),
      amount: '1.000',
      payee: 'Landlord',
      category: 'Housing',
    },
  })
  expect(future.status()).toBe(201)

  // The address belongs to this account: reload, back and forward work.
  await page.reload()
  await expect(page.getByRole('region', { name: 'Upcoming' })).toContainText('Landlord')
  await expect(balanceAfter('Upcoming')).toContainText('78.999,50')
  await expect(page.getByRole('region', { name: 'Movements' })).toContainText('Groceries · Weekly')
  await expect(balance).toContainText('79.999,50')
  await page.goBack()
  await expect(page.getByRole('row', { name: 'Daily bank' })).toContainText('79.999,50')
  await page.goForward()
  await expect(page.getByRole('heading', { name: 'Daily bank' })).toBeVisible()

  // Edit.
  const edit = page.getByRole('button', { name: /^Edit Corner shop/ })
  const editing = page.getByRole('dialog', { name: 'Edit movement' })
  await edit.focus()
  await press('Enter')
  await expect(editing.getByLabel('Category')).toHaveValue('Groceries')
  await editing.getByLabel('Amount').fill('25.000,50')
  await press('Enter')
  await expect(editing).toBeHidden()
  await expect(edit).toBeFocused()
  await expect(balance).toContainText('74.999,50')
  await expect(balanceAfter('Movements')).toContainText('74.999,50')
  await expect(balanceAfter('Upcoming')).toContainText('73.999,50')

  // Delete.
  await press('Enter')
  await editing.getByRole('button', { name: 'Delete movement' }).focus()
  await press('Enter')
  const question = page.getByRole('alertdialog', { name: 'Delete Corner shop, 25.000,50?' })
  await expect(question.getByRole('button', { name: 'Cancel' })).toBeFocused()
  await press('Tab')
  await press('Enter')
  await expect(editing).toBeHidden()
  await expect(edit).toHaveCount(0)
  await expect(add).toBeFocused()
  await expect(balance).toContainText('100.000,00')
  await expect(balanceAfter('Upcoming')).toContainText('99.000,00')
})
