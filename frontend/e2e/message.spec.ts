import { expect, test } from '@playwright/test'

test('the page shows the text returned by the API', async ({ page, request }) => {
  const response = await request.get('/api/message')
  const { text } = await response.json()
  expect(text).toBe('MoneyBriz API is running')

  await page.goto('/')
  await expect(page.getByText(text)).toBeVisible()
})
