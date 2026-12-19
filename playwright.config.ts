import { defineConfig, devices } from '@playwright/test';

/**
 * Regression pack config.
 * With no EXPLORATEST_BASE_URL set, the local Demo Shop is started automatically as the target.
 * Reporters are chosen on the command line in CI (list,json,junit,html); locally list + html.
 */
const baseURL = process.env.EXPLORATEST_BASE_URL || 'http://127.0.0.1:4400';
const useDemoShop = !process.env.EXPLORATEST_BASE_URL;

export default defineConfig({
  testDir: 'tests/regression',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0, // a pass on retry is reported as "flaky", feeding quarantine decisions
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: useDemoShop
    ? {
        command: 'node demo-shop/server.ts',
        // The pack checks the fixed shop by default. DEMO_SHOP_BUGS=on shows it catching the planted bugs.
        env: { DEMO_SHOP_BUGS: process.env.DEMO_SHOP_BUGS ?? 'off' },
        url: `${baseURL}/cart.js`,
        reuseExistingServer: !process.env.CI,
        timeout: 30_000,
      }
    : undefined,
});
