import { defineConfig, devices } from '@playwright/test';

// Runs against a running stack (docker compose up). E2E_BASE_URL defaults to the compose frontend.
// E2E_CHANNEL=msedge (or chrome) uses an installed browser instead of `npx playwright install chromium`.
const channel = process.env.E2E_CHANNEL || undefined;

export default defineConfig({
  testDir: './e2e',
  timeout: 90_000,
  retries: 0,
  workers: 1,
  use: {
    baseURL: process.env.E2E_BASE_URL || 'http://localhost:3000',
    screenshot: 'only-on-failure',
    trace: 'retain-on-failure',
  },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'], channel } },
    { name: 'mobile', use: { ...devices['Pixel 7'], channel } },
  ],
});
