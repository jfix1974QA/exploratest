import { AxeBuilder } from '@axe-core/playwright';
import { expect, type APIRequestContext, type BrowserContext, type Page } from '@playwright/test';

/** What a scenario gets from Playwright. page.request shares the page's cookies (and so its basket). */
export type Fixtures = { page: Page; context: BrowserContext; request: APIRequestContext };
export type Scenario = (f: Fixtures) => Promise<void>;

export const MOBILE = { width: 375, height: 812 };
export const PRODUCT_TITLES = ['Canvas Tote', 'Enamel Mug', 'Linen Apron'];
export const MONEY = /^-?£\d+\.\d{2}$/;

export type Cart = { item_count: number; items: { handle: string; quantity: number; price: number; final_line_price: number }[]; items_subtotal_price: number; total_discount: number; total_price: number; currency: string };

export async function addToBasket(page: Page, handle: string, quantity = 1): Promise<void> {
  await page.goto(`/products/${handle}`);
  if (quantity !== 1) await page.getByLabel('Quantity').fill(String(quantity));
  await page.getByRole('button', { name: 'Add to cart' }).click();
  await expect(page).toHaveURL(/\/cart$/);
}

export async function setQuantity(page: Page, title: string, quantity: number): Promise<void> {
  await page.goto('/cart');
  await page.getByLabel(`Quantity for ${title}`).fill(String(quantity));
  await page.getByRole('button', { name: `Update ${title}` }).click();
}

export async function applyDiscount(page: Page, code: string): Promise<void> {
  await page.goto('/cart');
  await page.getByLabel('Discount code').fill(code);
  await page.getByRole('button', { name: 'Apply' }).click();
}

export async function cart(page: Page): Promise<Cart> {
  return (await page.request.get('/cart.js')).json() as Promise<Cart>;
}

export async function placeOrder(page: Page, name = 'Test Buyer', email = 'buyer@example.test'): Promise<void> {
  await page.goto('/checkout');
  const form = page.locator('main form');
  await form.getByLabel('Full name').fill(name);
  await form.getByLabel('Email').fill(email);
  await form.getByRole('button', { name: 'Place test order' }).click();
}

export async function expectNoHorizontalScroll(page: Page): Promise<void> {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);
}

/** Every same-site link found on the given pages. */
export async function internalLinks(page: Page, paths: string[]): Promise<string[]> {
  const found = new Set<string>();
  for (const p of paths) {
    await page.goto(p);
    for (const href of await page.locator('a[href^="/"]').evaluateAll((as) => as.map((a) => a.getAttribute('href') ?? ''))) found.add(href);
  }
  return [...found];
}

export async function expectLinksWork(page: Page, links: string[]): Promise<void> {
  expect(links.length).toBeGreaterThan(0);
  const broken: string[] = [];
  for (const href of links) {
    const status = (await page.request.get(href)).status();
    if (status >= 400) broken.push(`${href} → ${status}`);
  }
  expect(broken, 'broken links').toEqual([]);
}

/** WCAG 2.2 AA violations from axe, optionally limited to some rules. */
export async function axeViolations(page: Page, rules?: string[]): Promise<string[]> {
  const builder = new AxeBuilder({ page });
  const { violations } = await (rules ? builder.withRules(rules) : builder.withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])).analyze();
  return violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`);
}

/** Server response time of the current page's navigation, in milliseconds. */
export async function responseTime(page: Page): Promise<number> {
  return page.evaluate(() => {
    const nav = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming;
    return nav.responseEnd - nav.requestStart;
  });
}
