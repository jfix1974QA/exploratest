import { mkdirSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { AxeBuilder } from '@axe-core/playwright';
import { chromium, type Browser, type Page } from '@playwright/test';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { newRunId, safeJoin, startWebApp } from '../../src/web/server.ts';

const WCAG_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const SCREENSHOTS = join(process.cwd(), 'docs', 'screenshots');

let app: Awaited<ReturnType<typeof startWebApp>>;
let browser: Browser;
let finishedRunId = '';

async function waitForIdle() {
  for (let i = 0; i < 600 && !app.isIdle(); i++) await new Promise((r) => setTimeout(r, 200));
  expect(app.isIdle()).toBe(true);
}

/** Every serious or minor WCAG 2.2 AA violation fails the test, with a readable list. */
async function expectAccessible(page: Page, label: string) {
  const { violations } = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze();
  expect(violations.map((v) => `${label}: ${v.id} (${v.impact}) ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([]);
}

beforeAll(async () => {
  const runsDir = mkdtempSync(join(tmpdir(), 'xt-web-'));
  // Bugs found during these tests become regression tests in a scratch pack, never in the repository.
  app = await startWebApp({ port: 0, runsDir, env: { DEMO_SHOP_BUGS: 'on', EXPLORATEST_REGRESSION_DIR: mkdtempSync(join(tmpdir(), 'xt-web-pack-')) } });
  browser = await chromium.launch();
  mkdirSync(SCREENSHOTS, { recursive: true });
});
afterAll(async () => {
  await browser?.close();
  await app?.close();
});

describe('helpers', () => {
  it('run ids are timestamped and unique', () => {
    expect(newRunId(new Date(2026, 11, 18, 9, 5, 7))).toMatch(/^20261218-090507-[0-9a-f]{4}$/);
    expect(newRunId()).not.toBe(newRunId());
  });
  it('safeJoin refuses paths that escape the base folder', () => {
    expect(safeJoin('/runs/a', 'sessions/x/trace.zip')).toMatch(/trace\.zip$/);
    expect(safeJoin('/runs/a', '../b/secret.json')).toBeNull();
    expect(safeJoin('/runs/a', '/etc/passwd')).toBeNull();
    expect(safeJoin('/runs/a', '')).toBeNull();
  });
});

describe('API', () => {
  const post = (body: unknown, headers: Record<string, string> = { 'content-type': 'application/json' }) =>
    fetch(`${app.url}/api/runs`, { method: 'POST', headers, body: JSON.stringify(body) });

  it('serves the app with strict security headers', async () => {
    const res = await fetch(app.url + '/');
    expect(res.status).toBe(200);
    expect(res.headers.get('content-security-policy')).toContain("script-src 'self'");
    expect(res.headers.get('content-security-policy')).toContain("frame-ancestors 'none'");
    expect(res.headers.get('x-content-type-options')).toBe('nosniff');
  });

  it('lists targets and flags missing secrets without revealing any', async () => {
    const targets = (await (await fetch(`${app.url}/api/targets`)).json()) as { id: string; needsSecret?: string }[];
    expect(targets.map((t) => t.id)).toEqual(expect.arrayContaining(['demo-shop', 'shopify-store']));
    expect(targets.find((t) => t.id === 'shopify-store')!.needsSecret).toBe('SHOPIFY_STOREFRONT_PASSWORD');
  });

  it('rejects cross-site and non-JSON requests to start runs', async () => {
    expect((await post({ target: 'demo-shop', mode: 'short' }, { 'content-type': 'text/plain' })).status).toBe(403);
    expect((await post({ target: 'demo-shop', mode: 'short' }, { 'content-type': 'application/json', origin: 'https://evil.test' })).status).toBe(403);
  });

  it('validates the request body and the target', async () => {
    expect((await post({ target: 'demo-shop', mode: 'huge' })).status).toBe(400);
    expect((await post({ target: '../etc', mode: 'short' })).status).toBe(400);
    expect((await post({ target: 'nope', mode: 'short' })).status).toBe(400);
  });

  it('lists the regression pack and only runs tests that are in it', async () => {
    // before any exploration the pack is empty: it only ever holds tests for bugs that were found
    expect(await (await fetch(`${app.url}/api/regression`)).json()).toEqual([]);
    expect((await post({ kind: 'regression', tests: [] })).status).toBe(400);
    expect((await post({ kind: 'regression', tests: ['../../evil.spec.ts:1'] })).status).toBe(400);
    expect((await post({ kind: 'regression', tests: ['--reporter=html'] })).status).toBe(400);
    const missing = await post({ kind: 'regression', tests: ['found/demo-shop/fp-00000000.spec.ts:24'] });
    expect(missing.status).toBe(400);
    expect(((await missing.json()) as { error: string }).error).toContain('Not in the regression pack');
  });

  it('runs one exploration at a time and serves its evidence safely', async () => {
    const res = await post({ target: 'demo-shop', mode: 'short', charters: ['landmark-navigation'], decider: 'heuristic', seed: 3 });
    expect(res.status).toBe(202);
    const { id } = (await res.json()) as { id: string };
    expect((await post({ target: 'demo-shop', mode: 'short' })).status).toBe(409);
    await waitForIdle();

    const { meta, result } = (await (await fetch(`${app.url}/api/runs/${id}`)).json()) as {
      meta: { status: string };
      result: { findings: { oracle: string; screenshot: string }[] };
    };
    expect(meta.status).toBe('completed');
    const broken = result.findings.find((f) => f.oracle === 'broken-links');
    expect(broken).toBeDefined();
    const shot = await fetch(`${app.url}/api/runs/${id}/files/${broken!.screenshot}`);
    expect(shot.status).toBe(200);
    expect(shot.headers.get('content-type')).toBe('image/png');

    for (const bad of ['..%2F..%2Fpackage.json', '..%5C..%5Cpackage.json', 'meta.json%00.png', 'log.txt']) {
      expect((await fetch(`${app.url}/api/runs/${id}/files/${bad}`)).status, bad).toBe(404);
    }
    expect((await fetch(`${app.url}/api/runs/..%2F..%2Fetc`)).status).toBe(404);
    finishedRunId = id;
  }, 120_000);
});

describe('web app accessibility (WCAG 2.2 AA)', () => {
  for (const colorScheme of ['light', 'dark'] as const) {
    it(`has no axe violations on any view in ${colorScheme} mode`, async () => {
      expect(finishedRunId).not.toBe('');
      const context = await browser.newContext({ colorScheme, viewport: { width: 1280, height: 900 } });
      const page = await context.newPage();
      await page.goto(`${app.url}/#/new`);
      await page.getByRole('checkbox', { name: /Landmark tour/ }).waitFor();
      await expectAccessible(page, 'new run');
      await page.getByText('Advanced options').click();
      await expectAccessible(page, 'new run (advanced open)');
      if (colorScheme === 'light') await page.screenshot({ path: join(SCREENSHOTS, 'web-new-run.png'), fullPage: true });

      await page.goto(`${app.url}/#/regression`);
      await page.getByRole('checkbox', { name: /^Select all \d+ tests$/ }).waitFor();
      await expectAccessible(page, 'regression pack');
      if (colorScheme === 'light') await page.screenshot({ path: join(SCREENSHOTS, 'web-regression.png'), fullPage: true });

      await page.goto(`${app.url}/#/runs`);
      await page.getByRole('table').waitFor();
      await expectAccessible(page, 'runs list');

      await page.goto(`${app.url}/#/runs/${finishedRunId}`);
      await page.getByRole('heading', { name: /^Findings \(\d+\)$/ }).waitFor();
      await expectAccessible(page, 'run detail');
      await page.locator('details.finding summary').first().click();
      await expectAccessible(page, 'run detail (finding open)');
      if (colorScheme === 'light') await page.screenshot({ path: join(SCREENSHOTS, 'web-run.png'), fullPage: true });

      // reflow at 320 CSS px (WCAG 1.4.10): no horizontal scrolling of the page itself
      await page.setViewportSize({ width: 320, height: 800 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);
      await context.close();
    }, 60_000);
  }

  it('can be used with the keyboard alone, from skip link to results', async () => {
    const page = await browser.newPage();
    await page.goto(`${app.url}/#/new`);
    await page.getByRole('checkbox', { name: /Landmark tour/ }).waitFor();
    expect(await page.evaluate(() => document.activeElement?.tagName)).toBe('BODY'); // first load must not steal focus

    await page.keyboard.press('Tab');
    expect(await page.evaluate(() => document.activeElement?.textContent)).toBe('Skip to main content');
    await page.keyboard.press('Enter');
    expect(await page.evaluate(() => document.activeElement?.id)).toBe('main');

    // tick the landmark charter with Space, pick the heuristic decider, then submit with Enter
    const charter = page.getByRole('checkbox', { name: /Landmark tour/ });
    for (let i = 0; i < 40 && !(await charter.evaluate((el) => el === document.activeElement)); i++) await page.keyboard.press('Tab');
    await page.keyboard.press('Space');
    expect(await charter.isChecked()).toBe(true);
    await page.getByText('Advanced options').focus();
    await page.keyboard.press('Enter');
    await page.getByLabel('Decision maker').focus();
    await page.getByLabel('Decision maker').selectOption('heuristic'); // native select: keyboard operable by the browser
    await page.getByRole('button', { name: 'Start run' }).focus();
    await page.keyboard.press('Enter');

    await page.waitForURL(/#\/runs\/\d{8}-\d{6}-[0-9a-f]{4}$/);
    await expect.poll(() => page.evaluate(() => document.activeElement?.tagName)).toBe('H1'); // in-app navigation moves focus to the new heading
    await page.locator('#run-status').getByText('Completed').waitFor({ timeout: 90_000 }); // live update when the run ends
    expect(await page.getByRole('table', { name: /Problems found/ }).isVisible()).toBe(true);
    expect(await page.getByRole('row', { name: /Broken link/ }).count()).toBeGreaterThan(0);
    await waitForIdle();
    await page.close();
  }, 120_000);

  it('shows an error summary that leads to the invalid field', async () => {
    const page = await browser.newPage();
    await page.goto(`${app.url}/#/new`);
    await page.getByRole('checkbox', { name: /Landmark tour/ }).waitFor();
    await page.getByText('Advanced options').click();
    await page.getByLabel('Seed').fill('-1');
    await page.getByRole('button', { name: 'Start run' }).click();
    const summary = page.getByRole('alert');
    await expect.poll(() => summary.evaluate((el) => el === document.activeElement)).toBe(true);
    expect(await page.getByLabel('Seed').getAttribute('aria-invalid')).toBe('true');
    await summary.getByRole('link', { name: /Seed must be a whole number/ }).click();
    expect(await page.evaluate(() => document.activeElement?.id)).toBe('seed');
    await page.close();
  });

  it('selects all approaches at once and shows a mixed state when some are ticked', async () => {
    const page = await browser.newPage();
    await page.goto(`${app.url}/#/new`);
    const all = page.getByRole('checkbox', { name: /^Select all \d+ approaches$/ });
    await all.waitFor();
    const charters = page.locator('input[name="charter"]');
    const n = await charters.count();
    expect(n).toBe(6);
    await expect.poll(() => page.locator('#charters-count').textContent()).toContain('None ticked');

    await all.check();
    for (let i = 0; i < n; i++) expect(await charters.nth(i).isChecked()).toBe(true);
    expect(await page.locator('#charters-count').textContent()).toBe(`${n} of ${n} ticked. All ${n} run, up to 20 steps each.`);
    expect(await page.getByRole('checkbox', { name: /^1\. / }).count()).toBe(1); // approaches are numbered

    await charters.first().uncheck();
    expect(await all.evaluate((el: HTMLInputElement) => el.indeterminate)).toBe(true);
    expect(await all.isChecked()).toBe(false);
    await all.check(); // a mixed box ticks everything
    expect(await charters.first().isChecked()).toBe(true);
    await all.uncheck();
    for (let i = 0; i < n; i++) expect(await charters.nth(i).isChecked()).toBe(false);
    await page.close();
  });
});

describe('regression pack in the web app', () => {
  it('holds a test for each bug found, linked from the run that found it', async () => {
    const page = await browser.newPage();
    await page.goto(`${app.url}/#/runs/${finishedRunId}`);
    await page.getByRole('heading', { name: /^Findings \(\d+\)$/ }).waitFor();
    expect(Number(await page.locator('#tests-added').textContent())).toBeGreaterThan(0);
    const broken = page.locator('details.finding', { hasText: 'Broken link' }).first();
    await broken.locator('summary').click();
    await expect.poll(() => broken.getByText(/added to the pack by this run|already in the pack/).count()).toBe(1);
    expect(await broken.locator('code', { hasText: /^found\/demo-shop\/fp-[0-9a-f]{8}\.spec\.ts$/ }).count()).toBe(1);
    await page.close();
  });

  it('runs the selected bug tests, which fail while their bugs are present', async () => {
    await waitForIdle();
    const context = await browser.newContext(); // axe needs a page from an explicit context
    const page = await context.newPage();
    await page.goto(`${app.url}/#/regression`);
    const all = page.getByRole('checkbox', { name: /^Select all \d+ tests$/ });
    await all.waitFor();
    expect(await all.isChecked()).toBe(true); // every test is ticked by default
    expect(await page.getByRole('checkbox', { name: /Broken link: \/shipping returns 404/ }).count()).toBe(1);

    await all.uncheck();
    await page.getByRole('button', { name: 'Run selected tests' }).click();
    const summary = page.getByRole('alert');
    await expect.poll(() => summary.evaluate((el) => el === document.activeElement)).toBe(true);
    expect(await summary.textContent()).toContain('Select at least one test');

    await page.getByRole('checkbox', { name: /Broken link: \/shipping returns 404/ }).check();
    expect(await page.locator('#tests-count').textContent()).toMatch(/^1 of \d+ tests selected\.$/);
    await page.getByRole('button', { name: 'Run selected tests' }).click();

    await page.waitForURL(/#\/runs\/\d{8}-\d{6}-[0-9a-f]{4}$/);
    await page.locator('#run-status').getByText('Completed').waitFor({ timeout: 90_000 });
    const rows = page.getByRole('table', { name: /Result of each selected test/ }).locator('tbody tr');
    expect(await rows.count()).toBe(1);
    expect(await rows.locator('.badge', { hasText: 'Failed' }).count()).toBe(1); // this web app runs the Demo Shop with its bugs on
    await page.locator('details.finding summary').first().click();
    expect(await page.getByText(/Bug fp-[0-9a-f]{8} is still present: Broken link/).first().isVisible()).toBe(true);
    await expectAccessible(page, 'regression run');

    await page.goto(`${app.url}/#/runs`);
    await page.getByRole('row', { name: /Regression pack .*0 of 1 passed, 1 failed/ }).waitFor();
    await waitForIdle();
    await context.close();
  }, 120_000);
});
