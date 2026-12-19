/** REG-021 API, REG-022 data integrity, REG-023 security (passive only), REG-024 single-user timings, REG-026 mobile, REG-027 accessibility, REG-028 SEO. */
import { expect, type Page } from '@playwright/test';
import { addToBasket, applyDiscount, axeViolations, cart, expectLinksWork, expectNoHorizontalScroll, internalLinks, MOBILE, placeOrder, responseTime, setQuantity, type Scenario } from './helpers.ts';

const PAGES = ['/', '/products/canvas-tote', '/cart', '/about'];
const RESPONSE_BUDGET_MS = 1000;

/** Time to load a page, in ms, measured by the browser (single user; never load testing). */
const timed =
  (prepare: (page: Page) => Promise<void>, path: string): Scenario =>
  async ({ page }) => {
    await prepare(page);
    await page.goto(path);
    expect(await responseTime(page), `${path} server response (ms)`).toBeLessThan(RESPONSE_BUDGET_MS);
  };
const nothing = async () => undefined;

const mobile =
  (body: Scenario): Scenario =>
  async (f) => {
    await f.page.setViewportSize(MOBILE);
    await body(f);
  };

const axeOn =
  (paths: string[], rules?: string[], prepare?: (page: Page) => Promise<void>): Scenario =>
  async ({ page }) => {
    if (prepare) await prepare(page);
    const problems: string[] = [];
    for (const p of paths) {
      await page.goto(p);
      problems.push(...(await axeViolations(page, rules)).map((v) => `${p}: ${v}`));
    }
    expect(problems).toEqual([]);
  };
const withItem = (page: Page) => addToBasket(page, 'canvas-tote');

export const quality: Record<string, Scenario> = {
  // ---------- REG-021 API (the Shopify-style /cart.js Ajax API) ----------
  'REG-021-10': async ({ request }) => {
    for (const form of [{ handle: 'canvas-tote', quantity: 'lots' }, { handle: '<script>', quantity: '1' }, { handle: 'canvas-tote', quantity: '1.5' }]) {
      expect((await request.post('/cart/add', { form })).status(), JSON.stringify(form)).toBe(400);
    }
  },
  'REG-021-11': async ({ request }) => {
    expect((await request.post('/cart/add', { form: { quantity: '1' } })).status()).toBe(400);
    expect((await request.post('/cart/update', { form: { quantity: '1' } })).status()).toBe(400);
  },
  'REG-021-12': async ({ request }) => {
    expect((await request.get('/cart.js')).status()).toBe(200);
    expect((await request.get('/products/no-such-product')).status()).toBe(404);
    const add = await request.post('/cart/add', { form: { handle: 'enamel-mug', quantity: '1' }, maxRedirects: 0 });
    expect(add.status()).toBe(303);
    expect(add.headers().location).toBe('/cart');
  },
  'REG-021-13': async ({ page }) => {
    await addToBasket(page, 'enamel-mug');
    const res = await page.request.get('/cart.js');
    expect(res.headers()['content-type']).toContain('application/json');
    const c = await res.json();
    for (const key of ['item_count', 'items', 'items_subtotal_price', 'total_discount', 'total_price', 'currency', 'cart_level_discount_applications']) expect(c, key).toHaveProperty(key);
    for (const key of ['handle', 'title', 'price', 'quantity', 'line_price', 'final_line_price']) expect(c.items[0], `items[0].${key}`).toHaveProperty(key);
  },
  'REG-021-14': async ({ page }) => {
    await addToBasket(page, 'enamel-mug', 2);
    const c = await cart(page);
    for (const n of [c.item_count, c.items_subtotal_price, c.total_discount, c.total_price]) expect(Number.isInteger(n)).toBe(true);
    expect(Array.isArray(c.items)).toBe(true);
    expect(typeof c.currency).toBe('string');
  },

  // ---------- REG-022 Data integrity (through the API, never direct database access) ----------
  'REG-022-12': async ({ page }) => {
    await addToBasket(page, 'canvas-tote', 2);
    await addToBasket(page, 'linen-apron');
    await applyDiscount(page, 'SAVE10');
    const c = await cart(page);
    expect(c.items_subtotal_price).toBe(c.items.reduce((n, i) => n + i.final_line_price, 0));
    expect(c.total_price).toBe(c.items_subtotal_price - c.total_discount);
    await expect(page.getByTestId('cart-total')).toHaveText(`£${(c.total_price / 100).toFixed(2)}`);
  },
  'REG-022-14': async ({ page }) => {
    await addToBasket(page, 'linen-apron');
    await applyDiscount(page, 'SAVE10');
    await setQuantity(page, 'Linen Apron', 2);
    const c = await cart(page);
    expect(c.total_discount).toBe(1000); // a fixed discount stays fixed as the basket grows
    expect(c.total_price).toBe(7000 - 1000);
  },
  'REG-022-16': async ({ page }) => {
    await addToBasket(page, 'enamel-mug', 3);
    const c = await cart(page);
    for (const i of c.items) expect(i.final_line_price).toBe(i.price * i.quantity); // whole pence, no floating-point drift
    expect(c.items_subtotal_price).toBe(3600);
  },
  'REG-022-20': async ({ page }) => {
    await addToBasket(page, 'enamel-mug');
    const before = await cart(page);
    await page.request.post('/cart/update', { form: { handle: 'enamel-mug', quantity: 'abc' } }); // a failed change
    await page.request.post('/checkout', { form: { name: '', email: '' } }); // a failed order
    expect(await cart(page)).toEqual(before);
  },

  // ---------- REG-023 Security (passive checks only; no attacks on live stores) ----------
  'REG-023-12': async ({ page }) => {
    let dialog = false;
    page.on('dialog', async (d) => ((dialog = true), await d.dismiss()));
    await addToBasket(page, 'enamel-mug');
    const payload = '<img src=x onerror=alert(1)>';
    await placeOrder(page, payload);
    await expect(page.getByText(`Thank you, ${payload}!`)).toBeVisible(); // shown as text, not run
    expect(await page.locator('main img').count()).toBe(0);
    expect(dialog).toBe(false);
  },
  'REG-023-14': async ({ request }) => {
    expect((await request.post('/cart/add', { form: { handle: 'canvas-tote', quantity: '1e9' } })).status()).toBe(400);
    expect((await request.post('/cart/discount', { form: { code: "' OR 1=1 --" } })).status()).toBeLessThan(500);
  },
  'REG-023-17': async ({ page }) => {
    await addToBasket(page, 'enamel-mug');
    await placeOrder(page, 'Test Buyer', 'private@example.test');
    expect(page.url()).not.toContain('private');
    expect(page.url()).not.toContain('Buyer');
  },
  'REG-023-22': async ({ page, context }) => {
    await page.goto('/');
    const sid = (await context.cookies()).find((c) => c.name === 'sid');
    expect(sid).toBeTruthy();
    expect(sid!.httpOnly).toBe(true);
    expect(sid!.sameSite).toBe('Lax');
    expect(await page.evaluate(() => document.cookie)).not.toContain('sid='); // not readable by scripts
  },

  // ---------- REG-024 Performance (single-user response times) ----------
  'REG-024-01': timed(nothing, '/'),
  'REG-024-02': timed(nothing, '/'),
  'REG-024-03': timed(nothing, '/products/linen-apron'),
  'REG-024-06': async ({ page }) => {
    await addToBasket(page, 'enamel-mug');
    const started = Date.now();
    await setQuantity(page, 'Enamel Mug', 2);
    await expect(page.getByLabel('Quantity for Enamel Mug')).toHaveValue('2');
    expect(Date.now() - started, 'basket update (ms)').toBeLessThan(2000);
  },
  'REG-024-07': timed(withItem, '/checkout'),

  // ---------- REG-026 Mobile responsiveness (375 × 812) ----------
  'REG-026-01': mobile(async ({ page }) => {
    await page.goto('/');
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    await expectNoHorizontalScroll(page);
  }),
  'REG-026-02': mobile(async ({ page }) => {
    await page.goto('/');
    await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Cart' }).click();
    await expect(page).toHaveURL(/\/cart$/);
  }),
  'REG-026-04': mobile(async ({ page }) => {
    await page.goto('/products/linen-apron');
    await expect(page.getByTestId('product-price')).toBeInViewport();
  }),
  'REG-026-09': mobile(async ({ page }) => {
    await addToBasket(page, 'canvas-tote');
    expect((await cart(page)).item_count).toBe(1);
  }),
  'REG-026-10': mobile(async ({ page }) => {
    await addToBasket(page, 'canvas-tote');
    await expect(page.getByTestId('cart-line')).toBeVisible();
    await expectNoHorizontalScroll(page);
  }),
  'REG-026-11': mobile(async ({ page }) => {
    await addToBasket(page, 'canvas-tote');
    await setQuantity(page, 'Canvas Tote', 2);
    await expect(page.getByTestId('cart-subtotal')).toHaveText('£40.00');
  }),
  'REG-026-14': mobile(async ({ page }) => {
    await addToBasket(page, 'canvas-tote');
    await page.goto('/checkout');
    for (const label of ['Full name', 'Email']) await expect(page.locator('main form').getByLabel(label)).toBeVisible();
    await expectNoHorizontalScroll(page);
  }),
  'REG-026-17': mobile(async ({ page }) => {
    await addToBasket(page, 'canvas-tote');
    await placeOrder(page);
    await expect(page.getByRole('heading', { level: 1, name: 'Order confirmed' })).toBeVisible();
  }),
  'REG-026-19': mobile(async ({ page }) => {
    await addToBasket(page, 'canvas-tote');
    expect(await axeViolations(page, ['target-size'])).toEqual([]); // WCAG 2.5.8: targets at least 24 × 24 px
  }),
  'REG-026-20': mobile(async ({ page }) => {
    for (const p of PAGES) {
      await page.goto(p);
      await expectNoHorizontalScroll(page);
    }
  }),
  'REG-026-21': mobile(async ({ page }) => {
    await page.goto('/');
    const size = await page.locator('main p').first().evaluate((el) => parseFloat(getComputedStyle(el).fontSize));
    expect(size).toBeGreaterThanOrEqual(14);
  }),

  // ---------- REG-027 Accessibility ----------
  'REG-027-01': async ({ page }) => {
    await page.goto('/products/canvas-tote');
    const add = page.getByRole('button', { name: 'Add to cart' });
    for (let i = 0; i < 20 && !(await add.evaluate((el) => el === document.activeElement)); i++) await page.keyboard.press('Tab');
    await expect(add).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL(/\/cart$/);
  },
  'REG-027-05': axeOn(PAGES, ['label', 'label-title-only']),
  'REG-027-06': async ({ page }) => {
    await addToBasket(page, 'enamel-mug');
    await applyDiscount(page, 'NOTACODE');
    await expect(page.getByRole('alert')).toBeVisible(); // announced to screen readers
  },
  'REG-027-07': axeOn(PAGES, ['color-contrast']),
  'REG-027-08': async ({ page }) => {
    for (const p of PAGES) {
      await page.goto(p);
      expect(await page.locator('h1').count(), p).toBe(1);
    }
  },
  'REG-027-11': axeOn(PAGES, ['button-name']),
  'REG-027-13': axeOn(['/cart'], undefined, withItem),
  'REG-027-14': axeOn(['/checkout'], undefined, withItem),
  'REG-027-18': async ({ page }) => {
    await page.setViewportSize({ width: 640, height: 400 }); // 1280 × 800 at 200% zoom
    for (const p of PAGES) {
      await page.goto(p);
      await expectNoHorizontalScroll(page);
    }
  },
  'REG-027-19': axeOn(PAGES),

  // ---------- REG-028 SEO ----------
  'REG-028-01': async ({ page }) => {
    const titles: string[] = [];
    for (const p of [...PAGES, '/products/enamel-mug']) {
      await page.goto(p);
      titles.push(await page.title());
    }
    expect(new Set(titles).size).toBe(titles.length);
  },
  'REG-028-03': async ({ page }) => {
    for (const p of PAGES) {
      await page.goto(p);
      expect(await page.locator('h1').count(), p).toBe(1);
    }
  },
  'REG-028-05': async ({ page }) => {
    await page.goto('/');
    for (const href of await page.locator('main li a').evaluateAll((as) => as.map((a) => a.getAttribute('href') ?? ''))) expect(href).toMatch(/^\/products\/[a-z0-9-]+$/);
  },
  'REG-028-14': async ({ page }) => {
    const res = await page.goto('/this-page-was-removed');
    expect(res?.status()).toBe(404); // a real 404, not a "soft 404" with status 200
  },
  'REG-028-15': async ({ page }) => {
    await expectLinksWork(page, await internalLinks(page, PAGES));
  },
  'REG-028-17': async ({ page }) => {
    await page.goto('/');
    expect(await page.locator('meta[name="viewport"]').getAttribute('content')).toContain('width=device-width');
  },
};
