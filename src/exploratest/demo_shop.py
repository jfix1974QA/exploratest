"""
Demo Shop: a tiny, dependency-free storefront used as Exploratest's local test target.

It deliberately contains planted bugs so the agent and oracles can be verified end to end.
Set DEMO_SHOP_BUGS=off to get the fixed version (used to check the oracles report no false positives).

Planted bugs (when DEMO_SHOP_BUGS is not "off"):
  B1 cart-math   The discount is never re-validated: emptying the cart leaves it applied, so the total goes negative.
  B2 server-500  Updating a cart line to a quantity above 10 crashes with HTTP 500.
  B3 page-error  The About page throws an uncaught JavaScript error.
  B4 a11y        The newsletter email input has no accessible label.
  B5 broken-link The footer "Shipping" link returns 404.

/cart.js mirrors the shape of Shopify's Ajax Cart API, so the same oracle works on both.
"""

from __future__ import annotations

import json
import os
import re
import threading
import uuid
from dataclasses import dataclass, field
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlsplit


@dataclass(frozen=True)
class Product:
    handle: str
    title: str
    price: int  # pence


PRODUCTS = [
    Product("canvas-tote", "Canvas Tote", 2000),
    Product("enamel-mug", "Enamel Mug", 1200),
    Product("linen-apron", "Linen Apron", 3500),
]
DISCOUNTS = {"SAVE10": {"amount": 1000, "min_subtotal": 2500}}
MAX_QTY = 10


@dataclass
class Cart:
    lines: dict[str, int] = field(default_factory=dict)
    discount: str | None = None


def _product(handle: str) -> Product | None:
    return next((p for p in PRODUCTS if p.handle == handle), None)


def compute_cart(cart: Cart, bugs: bool) -> dict:
    items: list[dict[str, Any]] = []
    for handle, quantity in cart.lines.items():
        p = _product(handle)
        assert p is not None
        items.append(
            {
                "handle": handle,
                "title": p.title,
                "price": p.price,
                "quantity": quantity,
                "line_price": p.price * quantity,
                "final_line_price": p.price * quantity,
            }
        )
    subtotal = sum(i["final_line_price"] for i in items)
    discount = DISCOUNTS.get(cart.discount) if cart.discount else None
    if not bugs and discount and subtotal < discount["min_subtotal"]:
        cart.discount = None  # fixed behaviour: re-validate on every change
        discount = None
    amount = discount["amount"] if discount else 0
    return {
        "item_count": sum(i["quantity"] for i in items),
        "items": items,
        "items_subtotal_price": subtotal,
        "cart_level_discount_applications": [{"title": cart.discount, "total_allocated_amount": amount}]
        if cart.discount and discount
        else [],
        "total_discount": amount,
        "total_price": subtotal - amount,  # B1: can go negative when bugs are on
        "currency": "GBP",
    }


def money(pence: int) -> str:
    return f"{'-' if pence < 0 else ''}£{abs(pence) / 100:.2f}"


_STYLE = (
    "body{font-family:system-ui,sans-serif;max-width:760px;margin:2rem auto;padding:0 1rem;color:#1a1a1a}nav a{margin-right:1rem}"
    "table{border-collapse:collapse;width:100%}td,th{padding:.4rem;border-bottom:1px solid #ddd;text-align:left}.error{color:#b00020}"
    "a,button{display:inline-block;min-height:24px;min-width:24px;line-height:24px;padding:2px 4px;margin:2px}input{min-height:24px}"
)


def layout(title: str, body: str, bugs: bool, extra_head: str = "") -> str:
    newsletter = (
        '<input type="email" name="email">'  # B4: no label and no accessible name
        if bugs
        else '<label for="nl-email">Email</label> <input id="nl-email" type="email" name="email" placeholder="you@example.com">'
    )
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · Demo Shop</title>{extra_head}
<style>{_STYLE}</style>
</head><body>
<header><nav aria-label="Main"><a href="/">Home</a><a href="/cart">Cart</a><a href="/about">About</a></nav></header>
<main><h1>{escape(title)}</h1>{body}</main>
<footer><nav aria-label="Footer"><a href="/shipping">Shipping</a> <a href="/about">About us</a></nav>
<form action="/newsletter" method="post">{newsletter} <button type="submit">Subscribe</button></form></footer>
</body></html>"""


_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _int(value: str) -> int | None:
    """Parses like the TypeScript original's Number() + Number.isInteger(): whole numbers only (also "1e3", " 7 ", "1.0")."""
    try:
        n = float(value) if value.strip() else 0.0
    except ValueError:
        return None
    return int(n) if n.is_integer() and abs(n) < 2**53 else None


class _Handler(BaseHTTPRequestHandler):
    server: DemoShopServer
    protocol_version = "HTTP/1.1"
    _body = ""

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002 - quiet by default
        pass

    def _send(
        self, status: int, body: str | bytes, content_type: str = "text/html; charset=utf-8", headers: dict[str, str] | None = None
    ) -> None:
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("content-type", content_type)
        self.send_header("content-length", str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _form(self) -> dict[str, str]:
        return {k: v[0] for k, v in parse_qs(self._body, keep_blank_values=True).items()}

    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def _handle(self, method: str) -> None:
        # Always read the whole body: bytes left unread would be parsed as the next request on this connection.
        length = int(self.headers.get("content-length") or 0)
        if length > 100_000:
            self.close_connection = True
            return self._send(413, "Request body too large", "text/plain")
        self._body = self.rfile.read(length).decode("utf-8", errors="replace") if length else ""
        try:
            self._route(method)
        except Exception:  # noqa: BLE001 - an unhandled error is a 500, like a real server (B2 relies on it)
            self._send(500, "Internal Server Error", "text/plain")

    def _route(self, method: str) -> None:
        url = urlsplit(self.path)
        path, query = url.path, parse_qs(url.query)
        bugs = self.server.bugs
        cookie = re.search(r"(?:^|;\s*)sid=([\w-]+)", self.headers.get("cookie") or "")
        cart = self.server.carts.get(cookie.group(1)) if cookie else None
        extra: dict[str, str] = {}
        if cart is None:
            sid = str(uuid.uuid4())
            cart = self.server.carts[sid] = Cart()
            extra["set-cookie"] = f"sid={sid}; Path=/; HttpOnly; SameSite=Lax"

        def page(status: int, title: str, body: str, head: str = "") -> None:
            self._send(status, layout(title, body, bugs, head), headers=extra)

        def redirect(to: str) -> None:
            self._send(303, "", headers={**extra, "location": to})

        if method == "GET" and path == "/":
            items = "".join(f'<li><a href="/products/{p.handle}">{escape(p.title)}</a> {money(p.price)}</li>' for p in PRODUCTS)
            return page(200, "Demo Shop", f"<p>Welcome! Use code <strong>SAVE10</strong> for £10 off orders over £25.</p><ul>{items}</ul>")

        product_match = re.fullmatch(r"/products/([\w-]+)", path)
        if method == "GET" and product_match:
            p = _product(product_match.group(1))
            if not p:
                return page(404, "Not found", "<p>Product not found.</p>")
            return page(
                200,
                p.title,
                f"""<p data-testid="product-price">{money(p.price)}</p>
<form action="/cart/add" method="post"><input type="hidden" name="handle" value="{p.handle}">
<label for="qty">Quantity</label> <input id="qty" type="number" name="quantity" value="1" min="1" max="{MAX_QTY}">
<button type="submit">Add to cart</button></form>""",
            )

        if method == "POST" and path == "/cart/add":
            f = self._form()
            handle, qty = f.get("handle", ""), _int(f.get("quantity", "1"))
            if not _product(handle) or qty is None or qty < 1 or qty > MAX_QTY:
                return page(400, "Error", '<p class="error">Invalid quantity.</p>')
            cart.lines[handle] = min(MAX_QTY, cart.lines.get(handle, 0) + qty)
            return redirect("/cart")

        if method == "POST" and path == "/cart/update":
            f = self._form()
            handle, qty = f.get("handle", ""), _int(f.get("quantity", "0"))
            if handle not in cart.lines or qty is None or qty < 0:
                return page(400, "Error", '<p class="error">Invalid quantity.</p>')
            if qty > MAX_QTY:
                if bugs:
                    raise RuntimeError(f"B2: quantity {qty} exceeds stock buffer")  # B2 → 500
                return page(400, "Error", f'<p class="error">Maximum quantity is {MAX_QTY}.</p>')
            if qty == 0:
                del cart.lines[handle]
            else:
                cart.lines[handle] = qty
            return redirect("/cart")

        if method == "POST" and path == "/cart/discount":
            code = self._form().get("code", "").strip().upper()
            d = DISCOUNTS.get(code)
            subtotal = compute_cart(cart, bugs)["items_subtotal_price"]
            error = "invalid" if not d else "minimum" if subtotal < d["min_subtotal"] else ""
            if not error:
                cart.discount = code
            return redirect(f"/cart?discount_error={error}" if error else "/cart")

        if method == "GET" and path == "/cart.js":
            return self._send(200, json.dumps(compute_cart(cart, bugs)), "application/json", extra)

        if method == "GET" and path == "/cart":
            c = compute_cart(cart, bugs)
            err = (query.get("discount_error") or [""])[0]
            message = {
                "invalid": "That discount code is not valid.",
                "minimum": "Your order does not meet the minimum spend for this code.",
            }.get(err, "")
            rows = "".join(
                f"""<tr data-testid="cart-line"><td>{escape(i["title"])}</td><td>{money(i["price"])}</td><td>
<form action="/cart/update" method="post"><input type="hidden" name="handle" value="{i["handle"]}">
<label for="q-{i["handle"]}">Quantity for {escape(i["title"])}</label> <input id="q-{i["handle"]}" type="number" name="quantity" value="{i["quantity"]}" min="0">
<button type="submit">Update {escape(i["title"])}</button></form></td><td>{money(i["final_line_price"])}</td></tr>"""
                for i in c["items"]
            )
            table = (
                f"<table><thead><tr><th>Product</th><th>Price</th><th>Quantity</th><th>Total</th></tr></thead><tbody>{rows}</tbody></table>"
                if c["items"]
                else "<p>Your cart is empty.</p>"
            )
            discount = (
                f'<p>Discount {escape(cart.discount or "")}: <span data-testid="cart-discount">-{money(c["total_discount"])}</span></p>'
                if c["total_discount"]
                else ""
            )
            body = f"""{table}
<form action="/cart/discount" method="post"><label for="code">Discount code</label> <input id="code" name="code"> <button type="submit">Apply</button></form>
{f'<p class="error" role="alert">{message}</p>' if message else ""}
{discount}
<p>Subtotal: <span data-testid="cart-subtotal">{money(c["items_subtotal_price"])}</span></p>
<p><strong>Total: <span data-testid="cart-total">{money(c["total_price"])}</span></strong></p>
{'<p><a href="/checkout">Checkout</a></p>' if c["items"] else ""}"""
            return page(200, "Your cart", body)

        if path == "/checkout":
            c = compute_cart(cart, bugs)
            if not c["items"]:
                return redirect("/cart")
            if method == "POST":
                f = self._form()
                name, email = f.get("name", "").strip(), f.get("email", "").strip()
                if not name or not _EMAIL.match(email):
                    return page(
                        422,
                        "Checkout",
                        '<p class="error" role="alert">Please enter your name and a valid email.</p><p><a href="/checkout">Back to checkout</a></p>',
                    )
                cart.lines.clear()
                cart.discount = None
                return page(
                    200, "Order confirmed", f"<p>Thank you, {escape(name)}! Your test order total was {money(c['total_price'])}.</p>"
                )
            return page(
                200,
                "Checkout",
                f"""<p>Total to pay: {money(c["total_price"])}</p><form method="post" action="/checkout">
<label for="name">Full name</label> <input id="name" name="name" autocomplete="name"><br>
<label for="email">Email</label> <input id="email" name="email" type="email" autocomplete="email"><br>
<button type="submit">Place test order</button></form>""",
            )

        if method == "GET" and path == "/about":
            script = (
                "<script>document.addEventListener('DOMContentLoaded',()=>{const team=undefined;team.render();});</script>" if bugs else ""
            )  # B3
            return page(200, "About", "<p>Demo Shop is a test target for Exploratest.</p>", script)

        if method == "GET" and path == "/shipping" and not bugs:  # B5: 404 when bugs are on
            return page(200, "Shipping", "<p>Free UK shipping on all test orders.</p>")

        if method == "POST" and path == "/newsletter":
            return page(200, "Subscribed", "<p>Thanks for subscribing.</p>")

        return page(404, "Not found", "<p>Page not found.</p>")


class DemoShopServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port: int, bugs: bool) -> None:
        super().__init__(("127.0.0.1", port), _Handler)
        self.bugs = bugs
        self.carts: dict[str, Cart] = {}

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}"


def bugs_from_env(env: dict[str, str] | os._Environ[str] | None = None) -> bool:
    return (env if env is not None else os.environ).get("DEMO_SHOP_BUGS") != "off"


def start_demo_shop(port: int = 0, bugs: bool | None = None) -> DemoShopServer:
    """Starts the shop on 127.0.0.1 in a background thread. Call .shutdown() and .server_close() to stop it."""
    server = DemoShopServer(port, bugs_from_env() if bugs is None else bugs)
    threading.Thread(target=server.serve_forever, name="demo-shop", daemon=True).start()
    return server


def main() -> None:
    port = int(os.environ.get("PORT", "4400"))
    server = DemoShopServer(port, bugs_from_env())
    print(f"Demo Shop listening on {server.url} (planted bugs {'ON' if server.bugs else 'OFF'})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
