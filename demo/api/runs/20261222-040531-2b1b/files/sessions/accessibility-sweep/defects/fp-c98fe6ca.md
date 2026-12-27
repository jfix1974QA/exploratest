# Defect candidate: Accessibility (serious): Elements must meet minimum color contrast ratio thresholds

| Field | Value |
|---|---|
| **ID** | fp-c98fe6ca |
| **Severity** | Medium |
| **Status** | Candidate: confirmed by a deterministic check |
| **Target** | Shopify QA store |
| **Page** | https://james-qa-shop.myshopify.com/ |
| **Found by** | accessibility check, charter accessibility-sweep |
| **Business rule broken** | Every page and form meets WCAG 2.2 AA. |
| **Expected** | The page loads without problems. |
| **Actual** | Accessibility (serious): Elements must meet minimum color contrast ratio thresholds |

## Steps to reproduce

1. Open https://james-qa-shop.myshopify.com/: the problem shows on the page as it loads.

## Details

```text
Ensure the contrast between foreground and background colors meets WCAG 2 AA minimum contrast ratio thresholds
WCAG: wcag2aa, wcag143
Help: https://dequeuniversity.com/rules/axe/4.14/color-contrast?application=axeAPI
Elements:
  #NoMediaStandardBadge-template--22398821138593__featured_collection-8873174991009: Fix any of the following:   Element has insufficient color contrast of 2.21 (foreground color: #ffffff, background color: #45c0b6, font size: 9.0pt (12px), font weight: normal). Expected contrast ratio of 4.5:1
```

## Evidence

Paths are relative to the run folder.

- **Screenshot:** `sessions/accessibility-sweep/screenshots/fp-c98fe6ca.png`
- **Playwright trace:** `sessions/accessibility-sweep/trace.zip`
- **Network log (HAR):** `sessions/accessibility-sweep/network.har`
- **Session log:** `sessions/accessibility-sweep/session.log`

**Application state when found**

- cart: 0 item(s) in 0 line(s), subtotal 0.00, total 0.00
- cookies: _shopify_analytics, _shopify_cmp, _shopify_essential, _shopify_marketing, cart_currency, localization

**Network during the step**

```text
GET /cdn/shop/files/theme_cover_image.jpg → 200 549 ms
GET /web-pixels@c0586973w354ce1fape7e61db6m37432854/custom/web-pixel-shopify-custom-pixel@0541/sandbox/modern/ → 200 101 ms
GET /cdn/shop/t/2/assets/component-predictive-search.css → 200 782 ms
GET /cdn/shop/t/2/assets/component-search.css → 200 641 ms
GET /cdn/shop/t/2/assets/component-menu-drawer.css → 200 643 ms
GET /cdn/shop/t/2/assets/component-cart-notification.css → 200 644 ms
GET /cdn/shop/t/2/assets/component-cart-items.css → 200 645 ms
POST /.well-known/shopify/monorail/unstable/produce_batch → 200 661 ms
POST /.well-known/shopify/monorail/unstable/produce_batch → 200 660 ms
GET /cdn/wpm/sc0586973w354ce1fape7e61db6m37432854m.js → 200 60 ms
POST /.well-known/shopify/monorail/unstable/produce_batch → 200 173 ms
POST /.well-known/shopify/monorail/unstable/produce_batch → 200 288 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/polyfills.CrtJ8CbL.js → 200 82 ms
GET /cdn/wpm/sc0586973w354ce1fape7e61db6m37432854m.js → 200 181 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/app.D2KUY9Z7.js → 200 35 ms
POST /.well-known/shopify/monorail/unstable/produce_batch → 200 140 ms
GET /web-pixels/strict/app/web-pixel-shopify-app-pixel@0541.js → 200 40 ms
GET /web-pixels@c0586973w354ce1fape7e61db6m37432854/web-pixel-shopify-app-pixel@0541/sandbox/worker.modern.js → 200 379 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/630ba094.BXvB0WVW.js → 200 38 ms
POST /.well-known/shopify/monorail/unstable/produce_batch → 200 136 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/4509beb0.hfrq2S_F.js → 200 43 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/6a2fc6d6.m_keYqhK.js → 200 61 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/f025431a.XKyaHtl9.js → 200 39 ms
POST /.well-known/shopify/monorail/unstable/produce_batch → 200 171 ms
POST /.well-known/shopify/monorail/unstable/produce_batch → 200 270 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/6ec9a0fa.obbs_Yua.js → 200 506 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/164ad2e3.1h7VWMK6.js → 200 56 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/8552d950.B4Tp2EMs.js → 200 115 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/fb3b4968.COrUSppQ.js → 200 44 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/7d6bf786.DwHtvE8x.js → 200 44 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/3f26c3ef.CHHLpgkt.js → 200 35 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/54acf5b3.Bp1BRheI.js → 200 175 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/8d436d3a.B9NZPN8R.js → 200 39 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/ebb5ab08.DqtAEbDy.js → 200 39 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/0dad2335.CILHiA8w.js → 200 56 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/c23acf06.bIWhYHgM.js → 200 44 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/fd30e6c0.DgpSEo3p.js → 200 55 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/55ee7703.BT7QUYJX.js → 200 63 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/d7ef96a6.evMgALpF.js → 200 169 ms
GET /cdn/shopifycloud/checkout-web/assets/c1/6f968da7.WDFOEIv5.js → 200 60 ms
```

**Console during the step**

```text
[error] Failed to load resource: the server responded with a status of 404 ()
[error] Failed to load resource: net::ERR_BLOCKED_BY_CLIENT.Inspector
[error] Failed to load resource: net::ERR_BLOCKED_BY_CLIENT.Inspector
[error] Failed to load resource: net::ERR_BLOCKED_BY_CLIENT.Inspector
[error] Failed to load resource: net::ERR_BLOCKED_BY_CLIENT.Inspector
[error] Failed to load resource: net::ERR_BLOCKED_BY_CLIENT.Inspector
[error] Failed to load resource: net::ERR_BLOCKED_BY_CLIENT.Inspector
[error] Failed to load resource: net::ERR_BLOCKED_BY_CLIENT.Inspector
[error] Failed to load resource: net::ERR_BLOCKED_BY_CLIENT.Inspector
```
