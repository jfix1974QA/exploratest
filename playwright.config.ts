import { defineConfig, devices } from '@playwright/test';

/**
 * Regression pack config.
 * With no EXPLORATEST_BASE_URL set, the local Demo Shop is started automatically as the target.
 * Reporters are chosen on the command line in CI (list,json,junit,html); locally list + html.
 */
const baseURL = process.env.EXPLORATEST_BASE_URL || 'http://127.0.0.1:4400';
const useDemoShop = !process.env.EXPLORATEST_BASE_URL;

export default defineConfig({
  // The regression pack: one test per bug found while exploring (src/harvest.ts).
  testDir: process.env.EXPLORATEST_REGRESSION_DIR || 'tests/regression',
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
        // Regression tests check that bugs stay fixed, so they run against the fixed Demo Shop by default.
        // DEMO_SHOP_BUGS=on brings the planted bugs back and the tests for them fail.
        env: { DEMO_SHOP_BUGS: process.env.DEMO_SHOP_BUGS ?? 'off' },
        url: `${baseURL}/cart.js`,
        reuseExistingServer: !process.env.CI,
        timeout: 30_000,
      }
    : undefined,
});
