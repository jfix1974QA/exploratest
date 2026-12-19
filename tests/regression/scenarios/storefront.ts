/** REG-001 navigation, REG-002 homepage, REG-003 product catalogue, REG-006 product details. */
import { expect } from '@playwright/test';
import { addToBasket, cart, expectLinksWork, expectNoHorizontalScroll, internalLinks, MOBILE, MONEY, PRODUCT_TITLES, responseTime, type Scenario } from './helpers.ts';

const mainNav = (page: import('@playwright/test').Page) => page.getByRole('navigation', { name: 'Main' });
const footerNav = (page: import('@playwright/test').Page) => page.getByRole('navigation', { name: 'Footer' });

/** Rejects a quantity in the browser and on the server: nothing reaches the basket. */
const rejectsQuantity =
  (value: string): Scenario =>
  async ({ page }) => {
    await page.goto('/products/canvas-tote');
    await page.getByLabel('Quantity').fill(value);
    await page.getByRole('button', { name: 'Add to cart' }).click();
    expect((await cart(page)).item_count).toBe(0);
    const direct = await page.request.post('/cart/add', { form: { handle: 'canvas-tote', quantity: value } });
    expect(direct.status()).toBe(400);
    expect((await cart(page)).item_count).toBe(0);
  };

export const storefront: Record<string, Scenario> = {
  // ---------- REG-001 Website navigation ----------
  'REG-001-01': async ({ page }) => {
    const res = await page.goto('/');
    expect(res?.status()).toBe(200);
    await expect(page.getByRole('heading', { level: 1, name: 'Demo Shop' })).toBeVisible();
  },
  'REG-001-02': async ({ page }) => {
    await page.goto('/');
    await expect(mainNav(page)).toBeVisible();
    for (const name of ['Home', 'Cart', 'About']) await expect(mainNav(page).getByRole('link', { name, exact: true })).toBeVisible();
  },
  'REG-001-03': async ({ page }) => {
    await page.goto('/');
    const hrefs = await mainNav(page).getByRole('link').evaluateAll((as) => as.map((a) => a.getAttribute('href') ?? ''));
    await expectLinksWork(page, hrefs);
  },
  'REG-001-06': async ({ page }) => {
    await page.goto('/');
    for (const [name, url, heading] of [
      ['Cart', /\/cart$/, 'Your cart'],
      ['About', /\/about$/, 'About'],
      ['Home', /\/$/, 'Demo Shop'],
    ] as const) {
      await mainNav(page).getByRole('link', { name, exact: true }).click();
      await expect(page).toHaveURL(url);
      await expect(page.getByRole('heading', { level: 1 })).toHaveText(heading);
    }
  },
  'REG-001-07': async ({ page }) => {
    await page.goto('/');
    const hrefs = await footerNav(page).getByRole('link').evaluateAll((as) => as.map((a) => a.getAttribute('href') ?? ''));
    await expectLinksWork(page, hrefs);
  },
  'REG-001-09': async ({ page }) => {
    const errors: string[] = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto('/');
    await footerNav(page).getByRole('link', { name: 'About us' }).click();
    await expect(page).toHaveURL(/\/about$/);
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('About');
    await page.waitForLoadState('load');
    expect(errors, 'JavaScript errors on the About page').toEqual([]);
  },
  'REG-001-14': async ({ page }) => {
    await page.goto('/');
    await mainNav(page).getByRole('link', { name: 'Cart' }).click();
    await expect(page).toHaveURL(/\/cart$/);
    await page.goBack();
    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Demo Shop');
  },
  'REG-001-15': async ({ page }) => {
    await page.goto('/');
    await mainNav(page).getByRole('link', { name: 'About' }).click();
    await page.goBack();
    await page.goForward();
    await expect(page).toHaveURL(/\/about$/);
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('About');
  },
  'REG-001-16': async ({ page }) => {
    await page.goto('/products/linen-apron');
    await page.reload();
    await expect(page).toHaveURL(/\/products\/linen-apron$/);
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Linen Apron');
  },
  'REG-001-17': async ({ page }) => {
    for (const path of ['/no-such-page', '/products/no-such-product']) {
      const res = await page.goto(path);
      expect(res?.status(), path).toBe(404);
      await expect(page.getByRole('heading', { level: 1 })).toHaveText('Not found');
      await expect(mainNav(page)).toBeVisible(); // the visitor can find their way back
    }
  },
  'REG-001-18': async ({ page }) => {
    await expectLinksWork(page, await internalLinks(page, ['/', '/cart', '/about', '/products/canvas-tote']));
  },

  // ---------- REG-002 Homepage ----------
  'REG-002-01': async ({ page }) => {
    await page.goto('/');
    await expect(page.getByText(/Welcome!/)).toBeVisible();
    await expect(page.locator('main li')).toHaveCount(PRODUCT_TITLES.length);
  },
  'REG-002-06': async ({ page }) => {
    await page.goto('/');
    for (const t of PRODUCT_TITLES) await expect(page.getByRole('link', { name: t })).toBeVisible();
  },
  'REG-002-09': async ({ page }) => {
    await page.goto('/');
    for (const t of PRODUCT_TITLES) await expect(page.locator('main li', { hasText: t })).toContainText(/£\d+\.\d{2}/);
  },
  'REG-002-10': async ({ page }) => {
    await page.goto('/');
    const prices = await page.locator('main li').evaluateAll((lis) => lis.map((li) => /(£\S+)$/.exec(li.textContent?.trim() ?? '')?.[1] ?? ''));
    for (const p of prices) expect(p).toMatch(MONEY);
  },
  'REG-002-12': async ({ page }) => {
    await page.goto('/');
    const form = page.locator('footer form');
    await expect(form.locator('input[type="email"]')).toBeVisible();
    await expect(form.getByRole('button', { name: 'Subscribe' })).toBeVisible();
  },
  'REG-002-14': async ({ page }) => {
    await page.setViewportSize(MOBILE);
    await page.goto('/');
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    await expect(page.getByRole('link', { name: 'Canvas Tote' })).toBeVisible();
    await expectNoHorizontalScroll(page);
  },
  'REG-002-15': async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto('/');
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    await expect(mainNav(page)).toBeVisible();
    await expectNoHorizontalScroll(page);
  },
  'REG-002-17': async ({ page }) => {
    const started = Date.now();
    await page.goto('/', { waitUntil: 'load' });
    expect(Date.now() - started, 'page load (ms)').toBeLessThan(3000);
    expect(await responseTime(page), 'server response (ms)').toBeLessThan(1000);
  },

  // ---------- REG-003 Product catalogue ----------
  'REG-003-01': async ({ page }) => {
    await page.goto('/');
    expect(await page.locator('main li a').allTextContents()).toEqual(PRODUCT_TITLES);
  },
  'REG-003-02': async ({ page }) => {
    await page.goto('/');
    for (const name of await page.locator('main li a').allTextContents()) expect(name.trim().length).toBeGreaterThan(0);
  },
  'REG-003-05': async ({ page }) => {
    await page.goto('/');
    for (const t of PRODUCT_TITLES) {
      const listed = /£\d+\.\d{2}/.exec((await page.locator('main li', { hasText: t }).textContent()) ?? '')?.[0];
      expect(listed, t).toBeTruthy();
    }
  },
  'REG-003-15': async ({ page }) => {
    await page.goto('/');
    const names = await page.locator('main li a').allTextContents();
    const hrefs = await page.locator('main li a').evaluateAll((as) => as.map((a) => a.getAttribute('href')));
    expect(new Set(names).size).toBe(names.length);
    expect(new Set(hrefs).size).toBe(hrefs.length);
  },
  'REG-003-16': async ({ page }) => {
    for (const t of PRODUCT_TITLES) {
      await page.goto('/');
      const listed = /£\d+\.\d{2}/.exec((await page.locator('main li', { hasText: t }).textContent()) ?? '')?.[0];
      await page.getByRole('link', { name: t }).click();
      await expect(page.getByRole('heading', { level: 1 })).toHaveText(t);
      await expect(page.getByTestId('product-price')).toHaveText(listed!); // same price as in the list
    }
  },

  // ---------- REG-006 Product details ----------
  'REG-006-01': async ({ page }) => {
    const res = await page.goto('/products/enamel-mug');
    expect(res?.status()).toBe(200);
  },
  'REG-006-02': async ({ page }) => {
    await page.goto('/products/enamel-mug');
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Enamel Mug');
    await expect(page).toHaveTitle(/Enamel Mug/);
  },
  'REG-006-05': async ({ page }) => {
    await page.goto('/products/enamel-mug');
    await expect(page.getByTestId('product-price')).toHaveText('£12.00');
  },
  'REG-006-16': async ({ page }) => {
    await addToBasket(page, 'enamel-mug', 3);
    expect((await cart(page)).items).toEqual([expect.objectContaining({ handle: 'enamel-mug', quantity: 3 })]);
  },
  'REG-006-17': rejectsQuantity('0'),
  'REG-006-18': rejectsQuantity('-1'),
  'REG-006-19': rejectsQuantity('999'),
  'REG-006-20': async ({ page }) => {
    await addToBasket(page, 'linen-apron');
    await expect(page.getByTestId('cart-line')).toContainText('Linen Apron');
  },
  'REG-006-24': async ({ page }) => {
    await page.setViewportSize(MOBILE);
    await page.goto('/products/canvas-tote');
    await expect(page.getByRole('button', { name: 'Add to cart' })).toBeVisible();
    await expectNoHorizontalScroll(page);
    await page.getByRole('button', { name: 'Add to cart' }).click();
    await expect(page).toHaveURL(/\/cart$/);
  },
};
