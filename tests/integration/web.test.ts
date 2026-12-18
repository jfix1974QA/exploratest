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
  app = await startWebApp({ port: 0, runsDir, env: { DEMO_SHOP_BUGS: 'on' } });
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
});
