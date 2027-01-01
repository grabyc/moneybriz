import { expect, test } from '@playwright/test'

test('adds, edits, reconciles and deletes a transfer with the keyboard', async ({
  page,
  request,
}) => {
  const ids: number[] = []
  for (const account of [
    { nickname: 'Pay bank', type: 'savings', opening_balance: '100.000' },
    { nickname: 'Pay card', type: 'credit_card', opening_balance: '80.000' },
  ]) {
    const created = await request.post('/api/accounts', {
      data: { ...account, currency: 'ARS', opening_date: '01/12/2026' },
    })
    expect(created.status()).toBe(201)
    ids.push((await created.json()).id)
  }
  const [bank, card] = ids

  const press = (key: string) => page.keyboard.press(key)
  const balance = page.getByText('Current balance').locator('..')
  const row = page.getByRole('region', { name: 'Movements' }).getByRole('row').nth(1)
  const add = page.getByRole('button', { name: 'Add movement' })
  const dialog = page.getByRole('dialog', { name: 'Add movement' })
  const editing = page.getByRole('dialog', { name: 'Edit transfer' })
  const from = dialog.getByLabel('From', { exact: true })
  const to = dialog.getByLabel('To', { exact: true })

  // Add: the arrows move between the three choices.
  await page.goto(`/#/accounts/${bank}`)
  await add.focus()
  await press('Enter')
  await expect(dialog.getByLabel('Money out')).toBeFocused()
  await press('ArrowDown')
  await press('ArrowDown')
  await expect(dialog.getByLabel('Transfer')).toBeChecked()
  await press('Tab')
  await expect(dialog.getByLabel('Date')).toBeFocused()
  await page.keyboard.type('05/12/2026')
  await press('Tab') // Open calendar
  await press('Tab')
  await page.keyboard.type('50.000,50')
  await press('Tab')
  await expect(from).toBeFocused()
  await expect(from.locator('option:checked')).toHaveText('Pay bank')

  // Saving without To shows the error and moves there.
  await dialog.getByLabel('Amount').press('Enter')
  await expect(dialog.getByText('Choose an account.')).toBeVisible()
  await expect(to).toBeFocused()
  await page.keyboard.type('Pay c') // Typing chooses in a list.
  await expect(to.locator('option:checked')).toHaveText('Pay card')
  await press('Tab')
  await expect(dialog.getByLabel('Note (optional)')).toBeFocused()
  await press('Enter')
  await expect(dialog).toBeHidden()
  await expect(add).toBeFocused()
  await expect(balance).toContainText('49.999,50')
  await expect(row).toContainText('To Pay card')
  await expect(row).toContainText('Transfer')

  // Edit from the other account.
  await page.goto(`/#/accounts/${card}`)
  await page.reload()
  await expect(balance).toContainText('-29.999,50')
  await expect(row).toContainText('From Pay bank')
  const edit = page.getByRole('button', { name: /^Edit From Pay bank/ })
  await edit.focus()
  await press('Enter')
  await expect(editing.getByLabel('From').locator('option:checked')).toHaveText('Pay bank')
  await editing.getByLabel('Amount').fill('40.000')
  await press('Enter')
  await expect(editing).toBeHidden()
  await expect(edit).toBeFocused()
  await expect(balance).toContainText('-40.000,00')

  // Reconcile here: the other account shows it unticked, but locked.
  const box = page.getByRole('checkbox', { name: /^Reconciled: / })
  await box.focus()
  await press('Space')
  await expect(box).toBeChecked()
  await expect(box).toHaveAttribute('aria-busy', 'false') // Saved.
  await page.goto(`/#/accounts/${bank}`)
  await page.reload()
  await expect(balance).toContainText('60.000,00')
  await expect(box).not.toBeChecked()
  const editHere = page.getByRole('button', { name: /^Edit To Pay card/ })
  await editHere.focus()
  await press('Enter')
  await expect(editing).toContainText('From Pay bank to Pay card, 05/12/2026, 40.000,00')
  await expect(editing).toContainText('reconciled in Pay card. Untick it there first.')
  await editing.getByRole('button', { name: 'Delete transfer' }).focus()
  await press('Enter')
  const question = page.getByRole('alertdialog')
  await expect(question).toContainText('It will be deleted from both accounts.')
  await press('Tab')
  await press('Enter')
  await expect(question).toContainText('This transfer is reconciled in Pay card.')
  await press('Escape')
  await expect(question).toBeHidden()
  await press('Escape')
  await expect(editing).toBeHidden()

  // Untick in the card, then delete from the bank. It is gone from both.
  await page.goto(`/#/accounts/${card}`)
  await page.reload()
  await box.focus()
  await press('Space')
  await expect(box).not.toBeChecked()
  await expect(box).toHaveAttribute('aria-busy', 'false')
  await page.goto(`/#/accounts/${bank}`)
  await page.reload()
  await editHere.focus()
  await press('Enter')
  await editing.getByRole('button', { name: 'Delete transfer' }).focus()
  await press('Enter')
  await expect(question.getByRole('button', { name: 'Cancel' })).toBeFocused()
  await press('Tab')
  await press('Enter')
  await expect(editing).toBeHidden()
  await expect(add).toBeFocused()
  await expect(balance).toContainText('100.000,00')
  await page.goto(`/#/accounts/${card}`)
  await page.reload()
  await expect(balance).toContainText('-80.000,00')
  await expect(page.getByText('No movements yet. Add the first one.')).toBeVisible()
})
