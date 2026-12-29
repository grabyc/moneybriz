import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: 'e2e',
  forbidOnly: true,
  // One test file at a time, in name order: they share the same data, and the first needs it empty.
  workers: 1,
  // US English shows month first, so the test proves that the app ignores the browser's order.
  use: { baseURL: 'http://127.0.0.1:8000', locale: 'en-US' },
  // Start the app with the documented command, so a broken command fails the test.
  webServer: {
    // A new temporary data folder each time, so the test never touches real data.
    command: 'MONEYBRIZ_DATA_DIR="$(mktemp -d)" ../start.sh',
    url: 'http://127.0.0.1:8000/api/message',
    reuseExistingServer: false,
    timeout: 180_000,
    stdout: 'pipe',
  },
})
