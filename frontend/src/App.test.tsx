import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App'
import { getMessage } from '@/client'

// Replace the generated client with a stand-in, so these tests need no server.
vi.mock('@/client', () => ({ getMessage: vi.fn() }))

afterEach(() => {
  cleanup()
  vi.resetAllMocks()
})

function apiReturns(text: string) {
  vi.mocked(getMessage).mockResolvedValue({ data: { text } } as never)
}

test('shows the text returned by the API', async () => {
  apiReturns('any text the API sends')
  render(<App />)
  expect(await screen.findByText('any text the API sends')).toBeTruthy()
})

test('shows a loading message until the API answers', () => {
  vi.mocked(getMessage).mockReturnValue(new Promise(() => {}) as never)
  render(<App />)
  expect(screen.getByText('Loading…')).toBeTruthy()
})

test('shows an error when the API call fails', async () => {
  vi.mocked(getMessage).mockRejectedValue(new Error('offline'))
  render(<App />)
  expect((await screen.findByRole('alert')).textContent).toBe('Could not reach the MoneyBriz API.')
})
