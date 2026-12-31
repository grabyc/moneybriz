import { expect, test } from '@playwright/test'

test('edits and deletes an account with the keyboard', async ({ page, request }) => {
  const created = await request.post('/api/accounts', {
    data: {
      nickname: 'Test card',
      type: 'credit_card',
      currency: 'USD',
      opening_balance: '80.000',
      opening_date: '01/12/2026',
    },
  })
  expect(created.status()).toBe(201)
  const listed = async () => {
    const { accounts } = await (await request.get('/api/accounts')).json()
    return accounts.find((account: { nickname: string }) => account.nickname === 'Test card')
  }

  // The form is filled in as it would be typed, and Esc discards the changes.
  await page.goto('/')
  // This is the only USD account, so the total is its balance.
  const usd = page.getByRole('region', { name: 'USD' })
  const total = usd.getByRole('row', { name: 'Total' })
  await expect(total).toContainText('-80.000,00')
  const edit = page.getByRole('button', { name: 'Edit Test card' })
  const dialog = page.getByRole('dialog', { name: 'Edit account' })
  await edit.focus()
  await page.keyboard.press('Enter')
  await expect(dialog.getByLabel('Nickname')).toHaveValue('Test card')
  await expect(dialog.getByLabel('Credit card')).toBeChecked()
  await expect(dialog.getByLabel('USD')).toBeChecked()
  await expect(dialog.getByLabel('Opening balance')).toHaveValue('80.000,00')
  await expect(dialog.getByLabel('Opening date')).toHaveValue('01/12/2026')
  await dialog.getByLabel('Opening balance').fill('1')
  await page.keyboard.press('Escape')
  await expect(dialog).toBeHidden()
  await expect(edit).toBeFocused()
  expect((await listed()).opening_balance).toBe('-80.000,00')

  // Save a new balance.
  await page.keyboard.press('Enter')
  await expect(dialog.getByLabel('Opening balance')).toHaveValue('80.000,00')
  await dialog.getByLabel('Opening balance').fill('90.000')
  await page.keyboard.press('Enter')
  await expect(dialog).toBeHidden()
  await expect(page.getByRole('row', { name: 'Test card' })).toContainText('-90.000,00')
  await expect(total).toContainText('-90.000,00')

  // Pressing Enter twice on Delete only cancels, because Cancel has the focus.
  await edit.focus()
  await page.keyboard.press('Enter')
  const question = page.getByRole('alertdialog', { name: 'Delete Test card?' })
  await dialog.getByRole('button', { name: 'Delete account' }).focus()
  await page.keyboard.press('Enter')
  await expect(question.getByRole('button', { name: 'Cancel' })).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(question).toBeHidden()
  await expect(dialog).toBeVisible()
  expect(await listed()).toBeTruthy()

  // Delete for real.
  await expect(dialog.getByRole('button', { name: 'Delete account' })).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(question.getByRole('button', { name: 'Cancel' })).toBeFocused()
  await page.keyboard.press('Tab')
  await expect(question.getByRole('button', { name: 'Delete' })).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(dialog).toBeHidden()
  await expect(edit).toHaveCount(0)
  await expect(usd).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Add account' })).toBeFocused()
  expect(await listed()).toBeUndefined()
})
