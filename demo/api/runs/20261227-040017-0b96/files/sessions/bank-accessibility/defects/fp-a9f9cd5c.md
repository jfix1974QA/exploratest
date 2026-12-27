# Defect candidate: Accessibility (critical): Images must have alternative text

| Field | Value |
|---|---|
| **ID** | fp-a9f9cd5c |
| **Severity** | High |
| **Status** | Candidate: confirmed by a deterministic check |
| **Target** | ParaBank demo bank |
| **Page** | http://localhost:8080/parabank/overview.htm |
| **Found by** | accessibility check, charter bank-accessibility |
| **Business rule broken** | Every page and form meets WCAG 2.2 AA. |
| **Expected** | The page loads without problems. |
| **Actual** | Accessibility (critical): Images must have alternative text |

## Steps to reproduce

1. Open http://localhost:8080/parabank/overview.htm: the problem shows on the page as it loads.

## Details

```text
Ensure <img> elements have alternative text or a role of none or presentation
WCAG: wcag2a, wcag111
Help: https://dequeuniversity.com/rules/axe/4.14/image-alt?application=axeAPI
Elements:
  .admin: Fix any of the following:   Element does not have an alt attribute   aria-label attribute does not exist or is empty   aria-labelledby attribute does not exist, references elements that do not exist or references elements that are empty   Element has no title attribute   Element's default semantics were not overridden with role="none" or role="presentation"
```

## Evidence

Paths are relative to the run folder.

- **Screenshot:** `sessions/bank-accessibility/screenshots/fp-a9f9cd5c.png`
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
