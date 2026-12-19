import { chromium, type Browser } from '@playwright/test';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { startDemoShop } from '../../demo-shop/server.ts';
import { authenticate, AuthError, hostChecker, installHostGuard } from '../../src/agent/guard.ts';
import { observe } from '../../src/agent/observe.ts';
import { loadProfile } from '../../src/config/load.ts';

describe('hostChecker', () => {
  const ok = hostChecker(['shop.test', 'LOCALHOST']);
  it('allows listed hosts, case-insensitively, on any port', () => {
    expect(ok('https://shop.test/cart')).toBe(true);
    expect(ok('http://localhost:4400/')).toBe(true);
  });
  it('rejects other hosts, look-alikes and junk', () => {
    expect(ok('https://evil.test/')).toBe(false);
    expect(ok('https://shop.test.evil.test/')).toBe(false);
    expect(ok('not a url')).toBe(false);
  });
});

describe('browser guards', () => {
  let browser: Browser;
  let shop: { url: string; close: () => Promise<void> };
  beforeAll(async () => {
    browser = await chromium.launch();
    shop = await startDemoShop({ port: 0, bugs: false });
  });
  afterAll(async () => {
    await shop.close();
    await browser.close();
  });

  it('blocks navigation and data sent to hosts outside the allow-list', async () => {
    const context = await browser.newContext();
    const blocked: string[] = [];
    await installHostGuard(context, hostChecker(['127.0.0.1']), blocked);
    const page = await context.newPage();
    await page.goto(shop.url + '/');
    await expect(page.goto('https://example.com/')).rejects.toThrow(/ERR_BLOCKED_BY_CLIENT/);
    // a blocked navigation loads the browser's error page, so check data-sending from a fresh page in the same context
    const page2 = await context.newPage();
    await page2.goto(shop.url + '/');
    const status = await page2.evaluate(() => fetch('https://example.com/collect', { method: 'POST', body: 'x' }).then(() => 'sent', () => 'blocked'));
    expect(status).toBe('blocked');
    expect(blocked).toEqual(['GET https://example.com/', 'POST https://example.com/collect']);
    await context.close();
  });

  it('observes elements with roles, names and replayable locators', async () => {
    const page = await browser.newPage();
    await page.goto(shop.url + '/products/canvas-tote');
    const obs = await observe(page);
    expect(obs.status).toBe('ok');
    const qty = obs.elements.find((e) => e.name === 'Quantity')!;
    expect(qty).toMatchObject({ role: 'spinbutton', inputType: 'number', min: 1, max: 10, form: 0 });
    expect(qty.locator).toBe('page.getByRole("main").getByRole("spinbutton", { name: "Quantity", exact: true })');
    expect(obs.elements.find((e) => e.name === 'Add to cart')).toMatchObject({ role: 'button', submits: true });
    // every generated locator must find exactly one element
    for (const e of obs.elements) {
      const count = await (new Function('page', `return ${e.locator}.count();`) as (p: typeof page) => Promise<number>)(page);
      expect(count, e.locator).toBe(1);
    }
    await page.close();
  });

  it('detects a visible CAPTCHA challenge', async () => {
    const page = await browser.newPage();
    await page.setContent('<h1>Verify you are human</h1><p>Complete the check to continue.</p>');
    expect((await observe(page)).status).toBe('blocked-captcha');
    await page.setContent('<script src="https://www.google.com/recaptcha/api.js" async></script><p>Normal page</p>');
    expect((await observe(page)).status).toBe('ok');
    await page.close();
  });

  it('requires the storefront password from the environment', async () => {
    const profile = loadProfile('shopify-store', process.cwd(), {});
    const page = await browser.newPage();
    await expect(authenticate(page, profile, {})).rejects.toThrow(AuthError);
    await expect(authenticate(page, profile, {})).rejects.toThrow(/SHOPIFY_STOREFRONT_PASSWORD/);
    await page.close();
  });
});
