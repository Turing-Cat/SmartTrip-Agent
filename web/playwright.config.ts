import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  outputDir: 'test-results',
  use: {
    baseURL: 'http://127.0.0.1:15173',
    trace: 'retain-on-failure',
  },
  webServer: [
    {
      command: 'SMARTTRIP_MODE=demo uv run uvicorn smarttrip_agent.api.app:create_app --factory --host 127.0.0.1 --port 18000',
      cwd: '..',
      url: 'http://127.0.0.1:18000/docs',
      reuseExistingServer: false,
    },
    {
      command: 'SMARTTRIP_API_PROXY=http://127.0.0.1:18000 npm run dev -- --host 127.0.0.1 --port 15173',
      cwd: '.',
      url: 'http://127.0.0.1:15173',
      reuseExistingServer: false,
    },
  ],
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'], browserName: 'chromium' } },
    { name: 'mobile', use: { ...devices['iPhone 13'], browserName: 'chromium' } },
  ],
})
