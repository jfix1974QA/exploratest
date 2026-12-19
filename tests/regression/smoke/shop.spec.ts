import { expect, test } from '@playwright/test';

test.describe('storefront smoke @smoke', () => {
  test('home page lists products @area-catalog', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByRole('link', { name: 'Canvas Tote' })).toBeVisible();
    await expect(page.getByRole('link', { name: 'Enamel Mug' })).toBeVisible();
  });

  test('add a product to the cart @area-cart', async ({ page }) => {
    await page.goto('/products/canvas-tote');
    await page.getByLabel('Quantity').fill('2');
    await page.getByRole('button', { name: 'Add to cart' }).click();
    await expect(page).toHaveURL(/\/cart$/);
    await expect(page.getByTestId('cart-subtotal')).toHaveText('£40.00');
  });

  test('apply a valid discount above the minimum spend @area-discounts', async ({ page }) => {
    await page.goto('/products/linen-apron');
    await page.getByRole('button', { name: 'Add to cart' }).click();
    await page.getByLabel('Discount code').fill('SAVE10');
    await page.getByRole('button', { name: 'Apply' }).click();
    await expect(page.getByTestId('cart-discount')).toHaveText('-£10.00');
    await expect(page.getByTestId('cart-total')).toHaveText('£25.00');
  });

  test('reject a discount below the minimum spend @area-discounts', async ({ page }) => {
    await page.goto('/products/enamel-mug');
    await page.getByRole('button', { name: 'Add to cart' }).click();
    await page.getByLabel('Discount code').fill('SAVE10');
    await page.getByRole('button', { name: 'Apply' }).click();
    await expect(page.getByRole('alert')).toHaveText(/minimum spend/);
    await expect(page.getByTestId('cart-total')).toHaveText('£12.00');
  });

  test('place a test order @area-checkout', async ({ page }) => {
    await page.goto('/products/enamel-mug');
    await page.getByRole('button', { name: 'Add to cart' }).click();
    await page.getByRole('link', { name: 'Checkout' }).click();
    const checkout = page.locator('main form');
    await checkout.getByLabel('Full name').fill('Test Buyer');
    await checkout.getByLabel('Email').fill('buyer@example.test');
    await checkout.getByRole('button', { name: 'Place test order' }).click();
    await expect(page.getByRole('heading', { name: 'Order confirmed' })).toBeVisible();
  });
});
