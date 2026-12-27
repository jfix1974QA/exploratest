# Defect candidate: Server error 503 on GET /checkout

| Field | Value |
|---|---|
| **ID** | fp-c6ed047c |
| **Severity** | High |
| **Status** | Candidate: confirmed by a deterministic check |
| **Target** | Shopify QA store |
| **Page** | https://james-qa-shop.myshopify.com/checkout |
| **Found by** | http-5xx check, charter error-recovery |
| **Business rule broken** | Customers never meet a server error: invalid input gets a clear message instead. |
| **Expected** | The page loads without problems. |
| **Actual** | Server error 503 on GET /checkout |

## Steps to reproduce

1. Open https://james-qa-shop.myshopify.com/checkout: the problem shows on the page as it loads.

## Details

```text
GET https://james-qa-shop.myshopify.com/checkout → 503 
```

## Evidence

Paths are relative to the run folder.

- **Screenshot:** `sessions/error-recovery/screenshots/fp-c6ed047c.png`
- **Playwright trace:** `sessions/error-recovery/trace.zip`
- **Network log (HAR):** `sessions/error-recovery/network.har`
- **Session log:** `sessions/error-recovery/session.log`

**Application state when found**

- cart: 0 item(s) in 0 line(s), subtotal 0.00, total 0.00
- cookies: _shopify_analytics, _shopify_cmp, _shopify_essential, _shopify_marketing, cart_currency, localization

**Network during the step**

```text
GET /cdn/shop/t/2/assets/details-modal.js → 200 493 ms
GET /cdn/shop/t/2/assets/cart.js → 200 493 ms
GET /cdn/shop/t/2/assets/search-form.js → 200 493 ms
GET /cdn/shop/t/2/assets/details-disclosure.js → 200 493 ms
GET /cdn/shopifycloud/perf-kit/shopify-perf-kit-3.19.1.min.js → 200 520 ms
GET /cdn/shop/t/2/assets/localization-form.js → 200 523 ms
GET /cdn/shop/t/2/assets/cart-drawer.js → 200 535 ms
GET /cdn/shop/t/2/assets/predictive-search.js → 200 525 ms
GET /cdn/shopifycloud/storefront/assets/shop_events_listener-819172a8.js → 200 499 ms
GET /cdn/shop/files/Main_b13ad453-477c-4ed1-9b43-81f3345adfd6.jpg → 200 654 ms
GET /cdn/shop/files/theme_cover_image.jpg → 200 922 ms
POST /api/collect → 204 528 ms
GET /cdn/shopifycloud/storefront/assets/storefront/webmcp-1a9c24cf.js → 200 502 ms
GET /cdn/wpm/bc0586973w354ce1fape7e61db6m37432854m.js → 200 1243 ms
GET /cdn/shop/files/snowboard_sky.jpg → 200 1231 ms
GET /cdn/shop/files/Main_589fc064-24a2-4236-9eaf-13b2bd35d21d.jpg → 200 1231 ms
GET /cdn/shop/files/theme_cover_image.jpg → 200 1185 ms
GET /cdn/shop/files/Main_0a40b01b-5021-48c1-80d1-aa8ab4876d3d.jpg → 200 1245 ms
GET /cdn/shop/files/Main_9129b69a-0c7b-4f66-b6cf-c4222f18028a.jpg → 200 1348 ms
GET /cdn/shop/files/Main_b13ad453-477c-4ed1-9b43-81f3345adfd6.jpg → 200 1349 ms
GET /cdn/shop/files/Main_0a4e9096-021a-4c1e-8750-24b233166a12.jpg → 200 1349 ms
GET /cdn/shop/files/Main_b13ad453-477c-4ed1-9b43-81f3345adfd6.jpg → 200 1291 ms
GET /cdn/shop/t/2/assets/component-predictive-search.css → 200 1687 ms
GET /cdn/shop/t/2/assets/component-cart-notification.css → 200 1604 ms
GET /cdn/shop/t/2/assets/component-search.css → 200 1617 ms
GET /cdn/shop/t/2/assets/component-menu-drawer.css → 200 1617 ms
GET /cdn/shop/t/2/assets/component-cart-items.css → 200 1617 ms
POST /.well-known/shopify/monorail/unstable/produce_batch → 200 1641 ms
POST /.well-known/shopify/monorail/unstable/produce_batch → 200 1631 ms
POST /.well-known/shopify/monorail/unstable/produce_batch → 200 294 ms
POST /.well-known/shopify/monorail/unstable/produce_batch → 200 320 ms
GET /web-pixels@c0586973w354ce1fape7e61db6m37432854/custom/web-pixel-shopify-custom-pixel@0541/sandbox/modern/ → 200 336 ms
GET /cdn/wpm/sc0586973w354ce1fape7e61db6m37432854m.js → 200 193 ms
GET /cdn/wpm/sc0586973w354ce1fape7e61db6m37432854m.js → 200 195 ms
GET /web-pixels/strict/app/web-pixel-shopify-app-pixel@0541.js → 200 49 ms
GET /web-pixels@c0586973w354ce1fape7e61db6m37432854/web-pixel-shopify-app-pixel@0541/sandbox/worker.modern.js → 200 650 ms
POST /.well-known/shopify/monorail/unstable/produce_batch ✗ net::ERR_ABORTED
GET /cdn/shopifycloud/checkout-web/assets/c1/polyfills.CrtJ8CbL.js ✗ net::ERR_ABORTED
POST /.well-known/shopify/monorail/unstable/produce_batch ✗ net::ERR_ABORTED
GET /checkout → 503 75 ms
```

**Console during the step**

```text
[error] Failed to load resource: the server responded with a status of 404 ()
[error] Failed to load resource: net::ERR_BLOCKED_BY_CLIENT.Inspector
[error] Failed to load resource: net::ERR_BLOCKED_BY_CLIENT.Inspector
[error] Failed to load resource: the server responded with a status of 503 ()
```
