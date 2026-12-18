import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { startDemoShop } from '../../demo-shop/server.ts';

/** Minimal cookie-keeping client so each test behaves like one shopper. */
function client(base: string) {
  let cookie = '';
  return async (path: string, form?: Record<string, string>) => {
    const res = await fetch(base + path, {
      method: form ? 'POST' : 'GET',
      headers: { cookie, ...(form ? { 'content-type': 'application/x-www-form-urlencoded' } : {}) },
      body: form ? new URLSearchParams(form).toString() : undefined,
      redirect: 'manual',
    });
    const set = res.headers.get('set-cookie');
    if (set) cookie = set.split(';')[0]!;
    return res;
  };
}
const cartJs = async (c: ReturnType<typeof client>) => (await c('/cart.js')).json() as Promise<{ total_price: number; items_subtotal_price: number; total_discount: number; item_count: number }>;

for (const bugs of [true, false]) {
  describe(`demo shop (bugs ${bugs ? 'on' : 'off'})`, () => {
    let shop: { url: string; close: () => Promise<void> };
    beforeAll(async () => {
      shop = await startDemoShop({ port: 0, bugs });
    });
    afterAll(async () => shop.close());

    it('adds to cart and computes totals', async () => {
      const c = client(shop.url);
      expect((await c('/cart/add', { handle: 'canvas-tote', quantity: '2' })).status).toBe(303);
      const cart = await cartJs(c);
      expect(cart).toMatchObject({ item_count: 2, items_subtotal_price: 4000, total_price: 4000 });
    });

    it('applies SAVE10 above the minimum and rejects it below', async () => {
      const c = client(shop.url);
      await c('/cart/add', { handle: 'enamel-mug', quantity: '1' });
      expect((await c('/cart/discount', { code: 'SAVE10' })).headers.get('location')).toBe('/cart?discount_error=minimum');
      await c('/cart/add', { handle: 'canvas-tote', quantity: '1' });
      expect((await c('/cart/discount', { code: 'save10' })).headers.get('location')).toBe('/cart');
      expect(await cartJs(c)).toMatchObject({ items_subtotal_price: 3200, total_discount: 1000, total_price: 2200 });
    });

    it(bugs ? 'B1: emptying the cart leaves the discount → negative total' : 'emptying the cart removes the discount', async () => {
      const c = client(shop.url);
      await c('/cart/add', { handle: 'linen-apron', quantity: '1' });
      await c('/cart/discount', { code: 'SAVE10' });
      await c('/cart/update', { handle: 'linen-apron', quantity: '0' });
      expect((await cartJs(c)).total_price).toBe(bugs ? -1000 : 0);
    });

    it(bugs ? 'B2: quantity above 10 returns 500' : 'quantity above 10 returns 400', async () => {
      const c = client(shop.url);
      await c('/cart/add', { handle: 'canvas-tote', quantity: '1' });
      expect((await c('/cart/update', { handle: 'canvas-tote', quantity: '11' })).status).toBe(bugs ? 500 : 400);
    });

    it(bugs ? 'B5: shipping page is a broken link (404)' : 'shipping page exists', async () => {
      expect((await client(shop.url)('/shipping')).status).toBe(bugs ? 404 : 200);
    });

    it(bugs ? 'B4: newsletter input has no label' : 'newsletter input is labelled', async () => {
      const html = await (await client(shop.url)('/')).text();
      expect(html.includes('for="nl-email"')).toBe(!bugs);
    });

    it('rejects invalid quantities and escapes output', async () => {
      const c = client(shop.url);
      expect((await c('/cart/add', { handle: 'canvas-tote', quantity: '-1' })).status).toBe(400);
      expect((await c('/cart/add', { handle: '<script>', quantity: '1' })).status).toBe(400);
      expect((await c('/products/nope')).status).toBe(404);
    });

    it('checkout validates input and clears the cart', async () => {
      const c = client(shop.url);
      await c('/cart/add', { handle: 'canvas-tote', quantity: '1' });
      expect((await c('/checkout', { name: '', email: 'x' })).status).toBe(422);
      const ok = await c('/checkout', { name: 'Test Buyer', email: 'buyer@example.test' });
      expect(ok.status).toBe(200);
      expect(await ok.text()).toContain('Order confirmed');
      expect((await cartJs(c)).item_count).toBe(0);
    });
  });
}
