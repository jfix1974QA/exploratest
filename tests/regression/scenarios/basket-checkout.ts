/** REG-007 basket, REG-011 checkout, REG-013 discounts, REG-016 confirmation, REG-018 stock, REG-030 end-to-end journeys. */
import { expect } from '@playwright/test';
import { addToBasket, applyDiscount, cart, expectNoHorizontalScroll, MOBILE, MONEY, placeOrder, setQuantity, type Scenario } from './helpers.ts';

const confirmed = (page: import('@playwright/test').Page) => page.getByRole('heading', { level: 1, name: 'Order confirmed' });

/** Two totes (£40) and a mug (£12): £52.00. */
const twoTotesAndAMug: Scenario = async ({ page }) => {
  await addToBasket(page, 'canvas-tote', 2);
  await addToBasket(page, 'enamel-mug');
};

export const basketAndCheckout: Record<string, Scenario> = {
  // ---------- REG-007 Shopping basket ----------
  'REG-007-01': async ({ page }) => {
    await addToBasket(page, 'canvas-tote');
    await expect(page.getByTestId('cart-line')).toHaveCount(1);
    expect((await cart(page)).item_count).toBe(1);
  },
  'REG-007-02': async (f) => {
    await twoTotesAndAMug(f);
    await expect(f.page.getByTestId('cart-line')).toHaveCount(2);
    expect((await cart(f.page)).item_count).toBe(3);
  },
  'REG-007-07': async ({ page }) => {
    await addToBasket(page, 'linen-apron');
    await expect(page.getByTestId('cart-line').locator('td').nth(1)).toHaveText('£35.00');
  },
  'REG-007-08': async ({ page }) => {
    await addToBasket(page, 'enamel-mug', 4);
    await expect(page.getByLabel('Quantity for Enamel Mug')).toHaveValue('4');
  },
  'REG-007-09': async ({ page }) => {
    await addToBasket(page, 'enamel-mug');
    await setQuantity(page, 'Enamel Mug', 3);
    await expect(page.getByLabel('Quantity for Enamel Mug')).toHaveValue('3');
    await expect(page.getByTestId('cart-line').locator('td').nth(3)).toHaveText('£36.00');
  },
  'REG-007-10': async ({ page }) => {
    await addToBasket(page, 'enamel-mug', 3);
    await setQuantity(page, 'Enamel Mug', 1);
    await expect(page.getByLabel('Quantity for Enamel Mug')).toHaveValue('1');
    await expect(page.getByTestId('cart-subtotal')).toHaveText('£12.00');
  },
  'REG-007-11': async (f) => {
    await twoTotesAndAMug(f);
    await setQuantity(f.page, 'Enamel Mug', 0);
    await expect(f.page.getByTestId('cart-line')).toHaveCount(1);
    await expect(f.page.getByTestId('cart-line')).toContainText('Canvas Tote');
  },
  'REG-007-12': async (f) => {
    await twoTotesAndAMug(f);
    await setQuantity(f.page, 'Enamel Mug', 0);
    await setQuantity(f.page, 'Canvas Tote', 0);
    expect((await cart(f.page)).item_count).toBe(0);
  },
  'REG-007-13': async ({ page }) => {
    await page.goto('/cart');
    await expect(page.getByText('Your cart is empty.')).toBeVisible();
    await expect(page.getByTestId('cart-total')).toHaveText('£0.00');
  },
  'REG-007-14': async (f) => {
    await twoTotesAndAMug(f);
    await expect(f.page.getByTestId('cart-subtotal')).toHaveText('£52.00');
    const c = await cart(f.page);
    expect(c.items_subtotal_price).toBe(c.items.reduce((n, i) => n + i.final_line_price, 0));
  },
  'REG-007-15': async ({ page }) => {
    await addToBasket(page, 'linen-apron');
    await applyDiscount(page, 'SAVE10');
    await expect(page.getByTestId('cart-discount')).toHaveText('-£10.00');
  },
  'REG-007-18': async (f) => {
    await twoTotesAndAMug(f);
    await applyDiscount(f.page, 'SAVE10');
    await expect(f.page.getByTestId('cart-total')).toHaveText('£42.00');
  },
  'REG-007-19': async (f) => {
    await twoTotesAndAMug(f);
    for (const id of ['cart-subtotal', 'cart-total']) expect(await f.page.getByTestId(id).textContent()).toMatch(MONEY);
    expect((await cart(f.page)).currency).toBe('GBP');
  },
  'REG-007-21': async ({ page }) => {
    await addToBasket(page, 'canvas-tote');
    await page.reload();
    await expect(page.getByTestId('cart-line')).toContainText('Canvas Tote');
  },
  'REG-007-22': async ({ page }) => {
    await addToBasket(page, 'canvas-tote');
    await page.goto('/about');
    await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Cart' }).click();
    await expect(page.getByTestId('cart-line')).toContainText('Canvas Tote');
  },
  'REG-007-23': async ({ page, context }) => {
    await addToBasket(page, 'canvas-tote');
    const second = await context.newPage();
    await second.goto('/cart');
    await expect(second.getByTestId('cart-line')).toContainText('Canvas Tote');
  },
  'REG-007-27': async ({ page }) => {
    await addToBasket(page, 'enamel-mug');
    await setQuantity(page, 'Enamel Mug', 11);
    await expect(page.getByText('Maximum quantity is 10.')).toBeVisible(); // a clear message, not a server error
    expect((await cart(page)).items[0]?.quantity).toBe(1);
  },
  'REG-007-29': async ({ page }) => {
    await addToBasket(page, 'enamel-mug');
    await setQuantity(page, 'Enamel Mug', 0);
    await expect(page.getByRole('link', { name: 'Checkout' })).toHaveCount(0);
    await page.goto('/checkout');
    await expect(page).toHaveURL(/\/cart$/);
  },
  'REG-007-30': async ({ page }) => {
    await page.setViewportSize(MOBILE);
    await addToBasket(page, 'canvas-tote');
    await expect(page.getByTestId('cart-line')).toBeVisible();
    await expect(page.getByRole('link', { name: 'Checkout' })).toBeVisible();
    await expectNoHorizontalScroll(page);
  },

  // ---------- REG-011 Checkout ----------
  'REG-011-01': async ({ page }) => {
    await addToBasket(page, 'enamel-mug');
    await placeOrder(page);
    await expect(confirmed(page)).toBeVisible();
  },
  'REG-011-02': async (f) => {
    await twoTotesAndAMug(f);
    await placeOrder(f.page);
    await expect(f.page.getByText('Your test order total was £52.00.')).toBeVisible();
  },
  'REG-011-03': async ({ page }) => {
    await addToBasket(page, 'enamel-mug');
    await page.goto('/checkout');
    await expect(page.locator('input[type="password"]')).toHaveCount(0); // no sign-in needed
    await placeOrder(page);
    await expect(confirmed(page)).toBeVisible();
  },
  'REG-011-12': async ({ page }) => {
    await addToBasket(page, 'enamel-mug');
    await placeOrder(page, 'Test Buyer', 'not-an-email');
    // the browser blocks a malformed email; the server must reject it too
    const res = await page.request.post('/checkout', { form: { name: 'Test Buyer', email: 'not-an-email' } });
    expect(res.status()).toBe(422);
    expect((await cart(page)).item_count).toBe(1);
  },
  'REG-011-14': async ({ page }) => {
    await addToBasket(page, 'enamel-mug');
    await placeOrder(page, '', '');
    await expect(page.getByRole('alert')).toHaveText('Please enter your name and a valid email.');
    expect((await cart(page)).item_count).toBe(1); // no order placed
  },
  'REG-011-20': async (f) => {
    await twoTotesAndAMug(f);
    await f.page.goto('/checkout');
    await expect(f.page.getByText('Total to pay: £52.00')).toBeVisible();
    await placeOrder(f.page);
    await expect(f.page.getByText(/total was £52\.00/)).toBeVisible();
  },
  'REG-011-21': async ({ page }) => {
    await addToBasket(page, 'linen-apron');
    await applyDiscount(page, 'SAVE10');
    await page.goto('/checkout');
    await expect(page.getByText('Total to pay: £25.00')).toBeVisible();
  },
  'REG-011-22': async ({ page }) => {
    await addToBasket(page, 'canvas-tote');
    await page.goto('/checkout');
    await expect(page.getByText(/^Total to pay: £\d+\.\d{2}$/)).toBeVisible();
    await expect(page.getByRole('button', { name: 'Place test order' })).toBeVisible();
  },
  'REG-011-23': async ({ page }) => {
    await addToBasket(page, 'canvas-tote');
    await page.getByRole('link', { name: 'Checkout' }).click();
    await page.goBack();
    await expect(page).toHaveURL(/\/cart$/);
    await expect(page.getByTestId('cart-line')).toContainText('Canvas Tote');
  },
  'REG-011-24': async ({ page }) => {
    await addToBasket(page, 'canvas-tote');
    await page.goto('/checkout');
    await page.reload();
    await expect(page.getByText('Total to pay: £20.00')).toBeVisible();
  },
  'REG-011-25': async ({ page }) => {
    await addToBasket(page, 'canvas-tote');
    await page.goto('/checkout');
    await page.goto('/');
    await page.goto('/checkout');
    await expect(page.getByText('Total to pay: £20.00')).toBeVisible();
  },
  'REG-011-26': async ({ page }) => {
    await addToBasket(page, 'canvas-tote', 2);
    await page.goto('/checkout');
    await page.goto('/about');
    expect((await cart(page)).items).toEqual([expect.objectContaining({ handle: 'canvas-tote', quantity: 2 })]);
  },
  'REG-011-30': async ({ page }) => {
    await addToBasket(page, 'enamel-mug');
    await page.getByRole('link', { name: 'Checkout' }).click();
    await placeOrder(page);
    await expect(confirmed(page)).toBeVisible();
    await expect(page).toHaveTitle(/Order confirmed/);
  },

  // ---------- REG-013 Discounts and promotions ----------
  'REG-013-01': async ({ page }) => {
    await addToBasket(page, 'linen-apron');
    await applyDiscount(page, 'SAVE10');
    await expect(page.getByTestId('cart-total')).toHaveText('£25.00');
  },
  'REG-013-02': async ({ page }) => {
    await addToBasket(page, 'linen-apron');
    await applyDiscount(page, 'NOTACODE');
    await expect(page.getByRole('alert')).toHaveText('That discount code is not valid.');
    await expect(page.getByTestId('cart-total')).toHaveText('£35.00');
  },
  'REG-013-06': async ({ page }) => {
    await addToBasket(page, 'canvas-tote', 3); // £60: a fixed £10, not a percentage
    await applyDiscount(page, 'SAVE10');
    await expect(page.getByTestId('cart-discount')).toHaveText('-£10.00');
    await expect(page.getByTestId('cart-total')).toHaveText('£50.00');
  },
  'REG-013-08': async ({ page }) => {
    await addToBasket(page, 'enamel-mug'); // £12, below the £25 minimum
    await applyDiscount(page, 'SAVE10');
    await expect(page.getByRole('alert')).toHaveText(/minimum spend/);
    await expect(page.getByTestId('cart-total')).toHaveText('£12.00');
  },
  'REG-013-17': async ({ page }) => {
    await addToBasket(page, 'linen-apron');
    await applyDiscount(page, 'SAVE10');
    const c = await cart(page);
    expect(c.total_discount).toBe(1000);
    expect(c.total_price).toBe(c.items_subtotal_price - c.total_discount);
  },
  'REG-013-19': async ({ page }) => {
    await addToBasket(page, 'linen-apron');
    await applyDiscount(page, 'save10'); // codes are not case-sensitive
    await page.goto('/checkout');
    await expect(page.getByText('Total to pay: £25.00')).toBeVisible();
  },
  'REG-013-20': async ({ page }) => {
    await addToBasket(page, 'linen-apron');
    await applyDiscount(page, 'SAVE10');
    await placeOrder(page);
    await expect(page.getByText(/total was £25\.00/)).toBeVisible();
  },
  'REG-013-23': async ({ page }) => {
    await addToBasket(page, 'linen-apron');
    await addToBasket(page, 'enamel-mug');
    await applyDiscount(page, 'SAVE10'); // £47 - £10
    await setQuantity(page, 'Linen Apron', 0); // £12 left: below the minimum spend
    const c = await cart(page);
    expect(c.total_price, 'total must not go negative or keep an invalid discount').toBe(1200);
    expect(c.total_discount).toBe(0);
  },

  // ---------- REG-016 Order confirmation ----------
  'REG-016-01': async ({ page }) => {
    await addToBasket(page, 'enamel-mug');
    await placeOrder(page);
    await expect(confirmed(page)).toBeVisible();
  },
  'REG-016-03': async ({ page }) => {
    await addToBasket(page, 'enamel-mug');
    await placeOrder(page, 'Ada Lovelace');
    await expect(page.getByText('Thank you, Ada Lovelace!')).toBeVisible();
  },
  'REG-016-06': async ({ page }) => {
    await addToBasket(page, 'canvas-tote', 2);
    await placeOrder(page);
    await expect(page.getByText(/total was £40\.00/)).toBeVisible();
  },
  'REG-016-18': async ({ page }) => {
    await page.setViewportSize(MOBILE);
    await addToBasket(page, 'enamel-mug');
    await placeOrder(page);
    await expect(confirmed(page)).toBeVisible();
    await expectNoHorizontalScroll(page);
  },

  // ---------- REG-018 Stock and inventory ----------
  'REG-018-06': async ({ page }) => {
    const res = await page.request.post('/cart/add', { form: { handle: 'canvas-tote', quantity: '11' } });
    expect(res.status()).toBe(400);
    await addToBasket(page, 'canvas-tote', 10);
    await addToBasket(page, 'canvas-tote', 5); // never more than the limit of 10
    expect((await cart(page)).items[0]?.quantity).toBe(10);
  },
  'REG-018-20': async ({ page }) => {
    await addToBasket(page, 'enamel-mug');
    const res = await page.request.post('/cart/update', { form: { handle: 'enamel-mug', quantity: '-5' } });
    expect(res.status()).toBe(400);
    expect((await cart(page)).items[0]?.quantity).toBe(1);
  },

  // ---------- REG-030 End-to-end business journeys ----------
  'E2E-001': async ({ page }) => {
    await page.goto('/');
    await page.getByRole('link', { name: 'Enamel Mug' }).click();
    await page.getByRole('button', { name: 'Add to cart' }).click();
    await page.getByRole('link', { name: 'Checkout' }).click();
    await placeOrder(page);
    await expect(confirmed(page)).toBeVisible();
    expect((await cart(page)).item_count).toBe(0); // basket emptied after the order
  },
  'E2E-003': async ({ page }) => {
    await addToBasket(page, 'canvas-tote');
    await addToBasket(page, 'enamel-mug', 2);
    await addToBasket(page, 'linen-apron');
    await expect(page.getByTestId('cart-total')).toHaveText('£79.00');
    await placeOrder(page);
    await expect(page.getByText(/total was £79\.00/)).toBeVisible();
  },
  'E2E-004': async ({ page }) => {
    await addToBasket(page, 'canvas-tote', 2);
    await applyDiscount(page, 'SAVE10');
    await expect(page.getByTestId('cart-total')).toHaveText('£30.00');
    await placeOrder(page);
    await expect(page.getByText(/total was £30\.00/)).toBeVisible();
  },
  'E2E-007': async ({ page }) => {
    const res = await page.goto('/products/sold-out-lamp');
    expect(res?.status()).toBe(404);
    const add = await page.request.post('/cart/add', { form: { handle: 'sold-out-lamp', quantity: '1' } });
    expect(add.status()).toBe(400);
    expect((await cart(page)).item_count).toBe(0);
  },
  'E2E-014': async ({ page }) => {
    await addToBasket(page, 'linen-apron');
    await page.goto('/checkout');
    await page.goto('/'); // leave without ordering
    expect((await cart(page)).items).toEqual([expect.objectContaining({ handle: 'linen-apron', quantity: 1 })]);
  },
  'E2E-015': async ({ page, context }) => {
    await addToBasket(page, 'linen-apron');
    await page.goto('/checkout');
    await page.close();
    const later = await context.newPage(); // the shopper comes back later in the same browser
    await later.goto('/cart');
    await expect(later.getByTestId('cart-line')).toContainText('Linen Apron');
    await later.getByRole('link', { name: 'Checkout' }).click();
    await expect(later.getByText('Total to pay: £35.00')).toBeVisible();
  },
  'E2E-025': async ({ page }) => {
    await page.setViewportSize(MOBILE);
    await page.goto('/');
    await page.getByRole('link', { name: 'Canvas Tote' }).click();
    await page.getByRole('button', { name: 'Add to cart' }).click();
    await page.getByRole('link', { name: 'Checkout' }).click();
    await placeOrder(page);
    await expect(confirmed(page)).toBeVisible();
  },
};
