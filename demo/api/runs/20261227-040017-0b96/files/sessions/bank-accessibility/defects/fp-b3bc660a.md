# Defect candidate: Accessibility (serious): All touch targets must be 24px large, or leave sufficient space

| Field | Value |
|---|---|
| **ID** | fp-b3bc660a |
| **Severity** | Medium |
| **Status** | Candidate: confirmed by a deterministic check |
| **Target** | ParaBank demo bank |
| **Page** | http://localhost:8080/parabank/overview.htm |
| **Found by** | accessibility check, charter bank-accessibility |
| **Business rule broken** | Every page and form meets WCAG 2.2 AA. |
| **Expected** | The page loads without problems. |
| **Actual** | Accessibility (serious): All touch targets must be 24px large, or leave sufficient space |

## Steps to reproduce

1. Open http://localhost:8080/parabank/overview.htm: the problem shows on the page as it loads.

## Details

```text
Ensure touch targets have sufficient size and space
WCAG: wcag22aa, wcag258
Help: https://dequeuniversity.com/rules/axe/4.14/target-size?application=axeAPI
Elements:
  a[data-xt-ref="1"]: Fix any of the following:   Target has insufficient size (137px by 22px, should be at least 24px by 24px)   Target has insufficient space to its closest neighbors. Safe clickable space has a diameter of 22px instead of at least 24px.
  a[data-xt-ref="2"]: Fix any of the following:   Target has insufficient size (137px by 22px, should be at least 24px by 24px)   Target has insufficient space to its closest neighbors. Safe clickable space has a diameter of 22px instead of at least 24px.
  a[data-xt-ref="3"]: Fix any of the following:   Target has insufficient size (137px by 22px, should be at least 24px by 24px)   Target has insufficient space to its closest neighbors. Safe clickable space has a diameter of 22px instead of at least 24px.
  a[data-xt-ref="4"]: Fix any of the following:   Target has insufficient size (137px by 22px, should be at least 24px by 24px)   Target has insufficient space to its closest neighbors. Safe clickable space has a diameter of 22px instead of at least 24px.
  a[data-xt-ref="5"]: Fix any of the following:   Target has insufficient size (137px by 22px, should be at least 24px by 24px)   Target has insufficient space to its closest neighbors. Safe clickable space has a diameter of 22px instead of at least 24px.
```

## Evidence

Paths are relative to the run folder.

- **Screenshot:** `sessions/bank-accessibility/screenshots/fp-b3bc660a.png`
- **Playwright trace:** `sessions/bank-accessibility/trace.zip`
- **Network log (HAR):** `sessions/bank-accessibility/network.har`
- **Session log:** `sessions/bank-accessibility/session.log`

**Application state when found**

- cookies: JSESSIONID

**Network during the step**

```text
GET /parabank/overview.htm → 200 24 ms
GET /parabank/template.css → 200 16 ms
GET /parabank/style.css → 200 19 ms
GET /parabank/webjars/jquery/4.1.0/jquery.min.js → 200 20 ms
GET /parabank/images/clear.gif → 200 32 ms
GET /parabank/images/logo.gif → 200 38 ms
GET /parabank/images/main-bg.gif → 200 173 ms
GET /parabank/images/topbg.gif → 200 173 ms
GET /parabank/images/bullet-hover.gif → 200 179 ms
GET /parabank/images/header-customer.jpg → 200 180 ms
GET /parabank/images/bullet-normal.gif → 200 192 ms
GET /parabank/images/home-normal.gif → 200 193 ms
GET /parabank/images/aboutus-normal.gif → 200 206 ms
GET /parabank/images/contact-normal.gif → 200 224 ms
GET /parabank/images/bodybg.gif → 200 226 ms
GET /parabank/images/bullet2-normal.gif → 200 227 ms
GET /parabank/images/sky-color-bg.gif → 200 233 ms
GET /parabank/images/gradhead.png → 200 236 ms
GET /parabank/images/footerbg.gif → 200 242 ms
GET /parabank/services_proxy/bank/customers/12212/accounts → 200 114 ms
GET /parabank/images/gradback.png → 200 44 ms
```
