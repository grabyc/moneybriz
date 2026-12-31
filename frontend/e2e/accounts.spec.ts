import { expect, test } from '@playwright/test'

test('creates an account with the keyboard and keeps it after a reload', async ({ page, request }) => {
  await page.goto('/')
  await expect(page.getByText('No accounts yet. Add your first one to start.')).toBeVisible()

  // Esc closes the dialog without saving.
  await page.getByRole('button', { name: 'Add account' }).focus()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('dialog')).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toBeHidden()

  // Enter in an empty form shows every error and moves to the first wrong field.
  await page.keyboard.press('Enter')
  await expect(page.getByLabel('Nickname')).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(page.getByText('Enter a nickname.')).toBeVisible()
  await expect(page.getByText('Choose Savings or Credit card.')).toBeVisible()
  await expect(page.getByText('Choose ARS or USD.')).toBeVisible()
  await expect(page.getByText('Enter the opening balance.')).toBeVisible()
  await expect(page.getByLabel('Nickname')).toBeFocused()

  // Fill it in without a mouse.
  await page.keyboard.type('Visa ARS')
  await page.keyboard.press('Tab')
  await page.keyboard.press('Space') // Savings
  await page.keyboard.press('ArrowDown') // Credit card
  await page.keyboard.press('Tab')
  await page.keyboard.press('Space') // ARS
  await page.keyboard.press('Tab')
  await page.keyboard.type('80.000')

  // The date is day first, although this browser is set to US English.
  await page.keyboard.press('Tab')
  const date = page.getByLabel('Opening date')
  await expect(date).toBeFocused()
  await date.fill('05/11/2026')
  await page.keyboard.press('Tab')
  await page.keyboard.press('Enter')
  const calendar = page.getByRole('dialog', { name: 'Calendar' })
  await expect(calendar.getByRole('grid', { name: 'November 2026' })).toBeVisible()

  // Esc closes only the calendar.
  await page.keyboard.press('Escape')
  await expect(calendar).toBeHidden()
  await expect(page.getByRole('dialog', { name: 'Add account' })).toBeVisible()

  // Pick the day before with the arrow keys.
  await page.keyboard.press('Enter')
  await expect(calendar.getByRole('button', { name: /November 5th, 2026/ })).toBeFocused()
  await page.keyboard.press('ArrowLeft')
  await page.keyboard.press('Enter')
  await expect(calendar).toBeHidden()
  await expect(date).toHaveValue('04/11/2026')

  await date.press('Enter')
  await expect(page.getByRole('dialog')).toBeHidden()

  const response = await request.get('/api/accounts')
  const { accounts } = await response.json()
  const [account] = accounts
  expect(account).toMatchObject({
    nickname: 'Visa ARS',
    type: 'credit_card',
    currency: 'ARS',
    opening_balance: '-80.000,00',
    is_debt: true,
    opening_date: '04/11/2026',
    current_balance: { amount: '-80.000,00', is_debt: true },
  })

  // The real page shows what the real API returned, also after a reload.
  for (const reload of [false, true]) {
    if (reload) await page.reload()
    const row = page.getByRole('region', { name: 'ARS' }).getByRole('row', { name: 'Visa ARS' })
    await expect(row).toContainText('Credit card')
    await expect(row).toContainText(account.current_balance.amount)
  }
})
