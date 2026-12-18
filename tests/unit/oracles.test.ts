import { chromium, type Browser, type Page } from '@playwright/test';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { startDemoShop } from '../../demo-shop/server.ts';
import { loadCatalog, loadProfile } from '../../src/config/load.ts';
import { CartMathOracle, createOracles, ORACLE_IDS } from '../../src/oracles/index.ts';
import { fingerprint, normalizePath, type Detection, type OracleContext } from '../../src/oracles/types.ts';

describe('cart-math invariants (pure)', () => {
  const ok = { item_count: 1, items: [{ final_line_price: 2000 }], items_subtotal_price: 2000, total_price: 1000, cart_level_discount_applications: [{ total_allocated_amount: 1000 }] };
  it('accepts a consistent cart', () => expect(CartMathOracle.invariants(ok)).toEqual([]));
  it('detects a negative total on an empty cart', () => {
    const rules = CartMathOracle.invariants({ item_count: 0, items: [], items_subtotal_price: 0, total_price: -1000, cart_level_discount_applications: [{ total_allocated_amount: 1000 }] }).map((b) => b.rule);
    expect(rules).toEqual(['total-not-negative', 'empty-cart-total-zero']);
  });
  it('detects subtotal and total mismatches', () => {
    const rules = CartMathOracle.invariants({ ...ok, items_subtotal_price: 2500, total_price: 2500 }).map((b) => b.rule);
    expect(rules).toEqual(['subtotal-equals-lines', 'total-equals-subtotal-minus-discounts']);
  });
});

describe('fingerprints', () => {
  it('ignore volatile path parts but separate different bugs', () => {
    expect(normalizePath('http://x/products/12?q=1')).toBe('/products/:n');
    const a = fingerprint({ oracle: 'http-5xx', rule: 'POST 500', url: 'http://x/orders/1' });
    expect(fingerprint({ oracle: 'http-5xx', rule: 'POST 500', url: 'http://x/orders/2' })).toBe(a);
    expect(fingerprint({ oracle: 'http-5xx', rule: 'GET 500', url: 'http://x/orders/1' })).not.toBe(a);
  });
  it('use the location key instead of the page when given', () => {
    const footer = { oracle: 'accessibility', rule: 'label', locationKey: 'footer input' };
    expect(fingerprint({ ...footer, url: 'http://x/cart' })).toBe(fingerprint({ ...footer, url: 'http://x/about' }));
    expect(fingerprint({ ...footer, url: 'http://x/cart', locationKey: '#code' })).not.toBe(fingerprint({ ...footer, url: 'http://x/cart' }));
  });
});

describe('oracle registry', () => {
  it('covers every oracle used by the catalogue and profiles', () => {
    const used = new Set([...loadCatalog().charters.flatMap((c) => c.oracles), ...loadProfile('demo-shop', process.cwd(), {}).oracles, ...loadProfile('shopify-store', process.cwd(), {}).oracles]);
    for (const id of used) expect(ORACLE_IDS).toContain(id);
  });
  it('rejects unknown oracles', () => expect(() => createOracles(['nope'])).toThrow(/Unknown oracle/));
});

/** Drives the planted-bug scenarios with every oracle attached and returns what they detected. */
async function runScenarios(browser: Browser, baseUrl: string): Promise<Detection[]> {
  const context = await browser.newContext();
  const page: Page = await context.newPage();
  const ctx: OracleContext = { page, isAllowedHost: (u) => new URL(u).host === new URL(baseUrl).host };
  const oracles = createOracles(ORACLE_IDS);
  oracles.forEach((o) => o.attach(ctx));
  const found: Detection[] = [];
  const check = async () => {
    for (const o of oracles) found.push(...(await o.check(ctx)));
  };

  await page.goto(baseUrl + '/');
  await check();
  await page.getByRole('link', { name: 'About', exact: true }).first().click();
  await page.waitForLoadState('load');
  await check();
  await page.getByRole('link', { name: 'Shipping' }).click();
  await check();
  await page.goto(baseUrl + '/products/linen-apron');
  await page.getByRole('button', { name: 'Add to cart' }).click();
  await page.getByLabel('Discount code').fill('SAVE10');
  await page.getByRole('button', { name: 'Apply' }).click();
  await check();
  await page.getByLabel('Quantity for Linen Apron').fill('11');
  await page.getByRole('button', { name: 'Update Linen Apron' }).click();
  await check();
  await page.goto(baseUrl + '/cart');
  await page.getByLabel('Quantity for Linen Apron').fill('0');
  await page.getByRole('button', { name: 'Update Linen Apron' }).click();
  await check();
  await context.close();
  return found;
}

describe('oracles against the demo shop', () => {
  let browser: Browser;
  beforeAll(async () => {
    browser = await chromium.launch();
  });
  afterAll(async () => browser.close());

  it('detect every planted bug', async () => {
    const shop = await startDemoShop({ port: 0, bugs: true });
    try {
      const found = await runScenarios(browser, shop.url);
      const keys = found.map((d) => `${d.oracle}:${d.rule}`);
      expect(keys).toContain('page-errors:TypeError: Cannot read properties of undefined (reading "")'); // B3
      expect(keys).toContain('http-5xx:POST 500'); // B2
      expect(keys).toContain('broken-links:404'); // B5
      expect(keys).toContain('accessibility:label'); // B4
      expect(keys).toContain('cart-math:total-not-negative'); // B1
      expect(keys).toContain('cart-math:empty-cart-total-zero'); // B1
      // the uncaught error is also echoed to the console in some browsers; never report network failures as console errors
      expect(found.filter((d) => d.oracle === 'console-errors').every((d) => !d.detail.startsWith('Failed to load resource'))).toBe(true);
    } finally {
      await shop.close();
    }
  });

  it('report nothing on the fixed shop (no false positives)', async () => {
    const shop = await startDemoShop({ port: 0, bugs: false });
    try {
      const found = await runScenarios(browser, shop.url);
      expect(found.map((d) => `${d.oracle}:${d.rule}: ${d.title}`)).toEqual([]);
    } finally {
      await shop.close();
    }
  });
});
