/**
 * Demo Shop: a tiny, dependency-free storefront used as Exploratest's local test target.
 *
 * It deliberately contains planted bugs so the agent and oracles can be verified end to end.
 * Set DEMO_SHOP_BUGS=off to get the fixed version (used to check oracles report no false positives).
 *
 * Planted bugs (when DEMO_SHOP_BUGS != "off"):
 *   B1 cart-math   Discount is never re-validated: emptying the cart leaves it applied → negative total.
 *   B2 server-500  Updating a cart line to a quantity above 10 crashes with HTTP 500.
 *   B3 console     The About page throws an uncaught JavaScript error.
 *   B4 a11y        The newsletter email input has no accessible label.
 *   B5 broken-link The footer "Shipping" link returns 404.
 *
 * The /cart.js endpoint mirrors the shape of Shopify's Ajax Cart API so the same oracle works on both.
 */
import { createServer, type IncomingMessage, type ServerResponse } from 'node:http';
import { randomUUID } from 'node:crypto';

export type Product = { handle: string; title: string; price: number }; // price in pence
type Cart = { lines: Map<string, number>; discount: string | null };

export const PRODUCTS: Product[] = [
  { handle: 'canvas-tote', title: 'Canvas Tote', price: 2000 },
  { handle: 'enamel-mug', title: 'Enamel Mug', price: 1200 },
  { handle: 'linen-apron', title: 'Linen Apron', price: 3500 },
];
export const DISCOUNTS: Record<string, { amount: number; minSubtotal: number }> = {
  SAVE10: { amount: 1000, minSubtotal: 2500 },
};
const MAX_QTY = 10;

export function computeCart(cart: Cart, bugs: boolean) {
  const items = [...cart.lines].map(([handle, quantity]) => {
    const p = PRODUCTS.find((x) => x.handle === handle)!;
    return { handle, title: p.title, price: p.price, quantity, line_price: p.price * quantity, final_line_price: p.price * quantity };
  });
  const subtotal = items.reduce((n, i) => n + i.final_line_price, 0);
  let discount = cart.discount ? DISCOUNTS[cart.discount] : undefined;
  if (!bugs && discount && subtotal < discount.minSubtotal) {
    cart.discount = null; // fixed behaviour: re-validate on every change
    discount = undefined;
  }
  const discountAmount = discount?.amount ?? 0;
  return {
    item_count: items.reduce((n, i) => n + i.quantity, 0),
    items,
    items_subtotal_price: subtotal,
    cart_level_discount_applications: cart.discount && discount ? [{ title: cart.discount, total_allocated_amount: discountAmount }] : [],
    total_discount: discountAmount,
    total_price: subtotal - discountAmount, // B1: can go negative when bugs are on
    currency: 'GBP',
  };
}

const money = (p: number) => `${p < 0 ? '-' : ''}£${(Math.abs(p) / 100).toFixed(2)}`;
const esc = (s: string) => s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!);

function layout(title: string, body: string, bugs: boolean, extraHead = ''): string {
  const newsletter = bugs
    ? `<input type="email" name="email">` // B4: no label and no accessible name
    : `<label for="nl-email">Email</label> <input id="nl-email" type="email" name="email" placeholder="you@example.com">`;
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(title)} · Demo Shop</title>${extraHead}
<style>body{font-family:system-ui,sans-serif;max-width:760px;margin:2rem auto;padding:0 1rem;color:#1a1a1a}nav a{margin-right:1rem}table{border-collapse:collapse;width:100%}td,th{padding:.4rem;border-bottom:1px solid #ddd;text-align:left}.error{color:#b00020}a,button{display:inline-block;min-height:24px;min-width:24px;line-height:24px;padding:2px 4px;margin:2px}input{min-height:24px}td input[type=number]{width:4rem}</style>
</head><body>
<header><nav aria-label="Main"><a href="/">Home</a><a href="/cart">Cart</a><a href="/about">About</a></nav></header>
<main><h1>${esc(title)}</h1>${body}</main>
<footer><nav aria-label="Footer"><a href="/shipping">Shipping</a> <a href="/about">About us</a></nav>
<form action="/newsletter" method="post">${newsletter} <button type="submit">Subscribe</button></form></footer>
</body></html>`;
}

async function readForm(req: IncomingMessage): Promise<URLSearchParams> {
  let data = '';
  for await (const chunk of req) {
    data += chunk;
    if (data.length > 1e5) break;
  }
  return new URLSearchParams(data);
}

export function startDemoShop(opts: { port?: number; bugs?: boolean } = {}) {
  const bugs = opts.bugs ?? process.env.DEMO_SHOP_BUGS !== 'off';
  const sessions = new Map<string, Cart>();

  const server = createServer(async (req, res) => {
    try {
      await handle(req, res);
    } catch (err) {
      res.writeHead(500, { 'content-type': 'text/plain' }).end('Internal Server Error');
      console.error(err);
    }
  });

  function send(res: ServerResponse, status: number, html: string, headers: Record<string, string> = {}) {
    res.writeHead(status, { 'content-type': 'text/html; charset=utf-8', ...headers }).end(html);
  }
  function redirect(res: ServerResponse, to: string, headers: Record<string, string> = {}) {
    res.writeHead(303, { location: to, ...headers }).end();
  }

  async function handle(req: IncomingMessage, res: ServerResponse) {
    const url = new URL(req.url ?? '/', 'http://localhost');
    const sid = /(?:^|;\s*)sid=([\w-]+)/.exec(req.headers.cookie ?? '')?.[1];
    let cart = sid ? sessions.get(sid) : undefined;
    const setCookie: Record<string, string> = {};
    if (!cart) {
      const id = randomUUID();
      cart = { lines: new Map(), discount: null };
      sessions.set(id, cart);
      setCookie['set-cookie'] = `sid=${id}; Path=/; HttpOnly; SameSite=Lax`;
    }
    const path = url.pathname;
    const method = req.method ?? 'GET';

    if (method === 'GET' && path === '/') {
      const list = PRODUCTS.map((p) => `<li><a href="/products/${p.handle}">${esc(p.title)}</a> ${money(p.price)}</li>`).join('');
      return send(res, 200, layout('Demo Shop', `<p>Welcome! Use code <strong>SAVE10</strong> for £10 off orders over £25.</p><ul>${list}</ul>`, bugs), setCookie);
    }

    const productMatch = /^\/products\/([\w-]+)$/.exec(path);
    if (method === 'GET' && productMatch) {
      const p = PRODUCTS.find((x) => x.handle === productMatch[1]);
      if (!p) return send(res, 404, layout('Not found', '<p>Product not found.</p>', bugs), setCookie);
      return send(
        res,
        200,
        layout(
          p.title,
          `<p data-testid="product-price">${money(p.price)}</p>
<form action="/cart/add" method="post"><input type="hidden" name="handle" value="${p.handle}">
<label for="qty">Quantity</label> <input id="qty" type="number" name="quantity" value="1" min="1" max="${MAX_QTY}">
<button type="submit">Add to cart</button></form>`,
          bugs,
        ),
        setCookie,
      );
    }

    if (method === 'POST' && path === '/cart/add') {
      const f = await readForm(req);
      const handle = f.get('handle') ?? '';
      const qty = Number(f.get('quantity') ?? '1');
      if (!PRODUCTS.some((p) => p.handle === handle) || !Number.isInteger(qty) || qty < 1 || qty > MAX_QTY) {
        return send(res, 400, layout('Error', '<p class="error">Invalid quantity.</p>', bugs), setCookie);
      }
      cart.lines.set(handle, Math.min(MAX_QTY, (cart.lines.get(handle) ?? 0) + qty));
      return redirect(res, '/cart', setCookie);
    }

    if (method === 'POST' && path === '/cart/update') {
      const f = await readForm(req);
      const handle = f.get('handle') ?? '';
      const qty = Number(f.get('quantity') ?? '0');
      if (!cart.lines.has(handle) || !Number.isInteger(qty) || qty < 0) {
        return send(res, 400, layout('Error', '<p class="error">Invalid quantity.</p>', bugs), setCookie);
      }
      if (qty > MAX_QTY) {
        if (bugs) throw new Error(`B2: quantity ${qty} exceeds stock buffer`); // B2 → 500
        return send(res, 400, layout('Error', `<p class="error">Maximum quantity is ${MAX_QTY}.</p>`, bugs), setCookie);
      }
      if (qty === 0) cart.lines.delete(handle);
      else cart.lines.set(handle, qty);
      return redirect(res, '/cart', setCookie);
    }

    if (method === 'POST' && path === '/cart/discount') {
      const f = await readForm(req);
      const code = (f.get('code') ?? '').trim().toUpperCase();
      const d = DISCOUNTS[code];
      const subtotal = computeCart(cart, bugs).items_subtotal_price;
      const error = !d ? 'invalid' : subtotal < d.minSubtotal ? 'minimum' : '';
      if (!error) cart.discount = code;
      return redirect(res, error ? `/cart?discount_error=${error}` : '/cart', setCookie);
    }

    if (method === 'GET' && path === '/cart.js') {
      res.writeHead(200, { 'content-type': 'application/json', ...setCookie }).end(JSON.stringify(computeCart(cart, bugs)));
      return;
    }

    if (method === 'GET' && path === '/cart') {
      const c = computeCart(cart, bugs);
      const err = url.searchParams.get('discount_error');
      const errMsg = err === 'invalid' ? 'That discount code is not valid.' : err === 'minimum' ? 'Your order does not meet the minimum spend for this code.' : '';
      const rows = c.items
        .map(
          (i) => `<tr data-testid="cart-line"><td>${esc(i.title)}</td><td>${money(i.price)}</td><td>
<form action="/cart/update" method="post"><input type="hidden" name="handle" value="${i.handle}">
<label for="q-${i.handle}">Quantity for ${esc(i.title)}</label> <input id="q-${i.handle}" type="number" name="quantity" value="${i.quantity}" min="0">
<button type="submit">Update ${esc(i.title)}</button></form></td><td>${money(i.final_line_price)}</td></tr>`,
        )
        .join('');
      const body = `${c.items.length ? `<table><thead><tr><th>Product</th><th>Price</th><th>Quantity</th><th>Total</th></tr></thead><tbody>${rows}</tbody></table>` : '<p>Your cart is empty.</p>'}
<form action="/cart/discount" method="post"><label for="code">Discount code</label> <input id="code" name="code"> <button type="submit">Apply</button></form>
${errMsg ? `<p class="error" role="alert">${errMsg}</p>` : ''}
${c.total_discount ? `<p>Discount ${esc(cart.discount ?? '')}: <span data-testid="cart-discount">-${money(c.total_discount)}</span></p>` : ''}
<p>Subtotal: <span data-testid="cart-subtotal">${money(c.items_subtotal_price)}</span></p>
<p><strong>Total: <span data-testid="cart-total">${money(c.total_price)}</span></strong></p>
${c.items.length ? '<p><a href="/checkout">Checkout</a></p>' : ''}`;
      return send(res, 200, layout('Your cart', body, bugs), setCookie);
    }

    if (path === '/checkout') {
      const c = computeCart(cart, bugs);
      if (!c.items.length) return redirect(res, '/cart', setCookie);
      if (method === 'POST') {
        const f = await readForm(req);
        const name = (f.get('name') ?? '').trim();
        const email = (f.get('email') ?? '').trim();
        if (!name || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) {
          return send(res, 422, layout('Checkout', '<p class="error" role="alert">Please enter your name and a valid email.</p><p><a href="/checkout">Back to checkout</a></p>', bugs), setCookie);
        }
        cart.lines.clear();
        cart.discount = null;
        return send(res, 200, layout('Order confirmed', `<p>Thank you, ${esc(name)}! Your test order total was ${money(c.total_price)}.</p>`, bugs), setCookie);
      }
      return send(
        res,
        200,
        layout(
          'Checkout',
          `<p>Total to pay: ${money(c.total_price)}</p><form method="post" action="/checkout">
<label for="name">Full name</label> <input id="name" name="name" autocomplete="name"><br>
<label for="email">Email</label> <input id="email" name="email" type="email" autocomplete="email"><br>
<button type="submit">Place test order</button></form>`,
          bugs,
        ),
        setCookie,
      );
    }

    if (method === 'GET' && path === '/about') {
      const script = bugs ? `<script>document.addEventListener('DOMContentLoaded',()=>{const team=undefined;team.render();});</script>` : ''; // B3
      return send(res, 200, layout('About', '<p>Demo Shop is a test target for Exploratest.</p>', bugs, script), setCookie);
    }

    if (method === 'GET' && path === '/shipping' && !bugs) {
      return send(res, 200, layout('Shipping', '<p>Free UK shipping on all test orders.</p>', bugs), setCookie); // B5 when bugs on → 404
    }

    if (method === 'POST' && path === '/newsletter') {
      return send(res, 200, layout('Subscribed', '<p>Thanks for subscribing.</p>', bugs), setCookie);
    }

    return send(res, 404, layout('Not found', '<p>Page not found.</p>', bugs), setCookie);
  }

  const port = opts.port ?? Number(process.env.PORT ?? 4400);
  return new Promise<{ url: string; close: () => Promise<void> }>((resolve) => {
    server.listen(port, '127.0.0.1', () => {
      const addr = server.address();
      const actual = typeof addr === 'object' && addr ? addr.port : port;
      resolve({
        url: `http://127.0.0.1:${actual}`,
        close: () =>
          new Promise<void>((r) => {
            server.closeAllConnections();
            server.close(() => r());
          }),
      });
    });
  });
}

if (import.meta.main) {
  const { url } = await startDemoShop();
  console.log(`Demo Shop listening on ${url} (planted bugs ${process.env.DEMO_SHOP_BUGS === 'off' ? 'OFF' : 'ON'})`);
}
