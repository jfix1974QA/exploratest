# Defect candidate: Accessibility (serious): Elements must meet minimum color contrast ratio thresholds

| Field | Value |
|---|---|
| **ID** | fp-2c00de7a |
| **Severity** | Medium |
| **Status** | Candidate: confirmed by a deterministic check |
| **Target** | ParaBank demo bank |
| **Page** | http://localhost:8080/parabank/billpay.htm |
| **Found by** | accessibility check, charter bank-accessibility |
| **Business rule broken** | Every page and form meets WCAG 2.2 AA. |
| **Expected** | /parabank/billpay.htm loads without errors. |
| **Actual** | Accessibility (serious): Elements must meet minimum color contrast ratio thresholds; Accessibility (critical): Form elements must have labels; Accessibility (critical): Select element must have an accessible name |

## Steps to reproduce

| # | Step | Playwright | Expected | Actual |
|---|---|---|---|---|
| 1 | Click the "12789" link | `page.get_by_role("link", name="12789", exact=True).click()` | Opens /parabank/activity.htm without errors. | Accessibility (serious): Elements must meet minimum color contrast ratio thresholds; Accessibility (critical): Select element must have an accessible name; Accessibility (serious): All touch targets must be 24px large, or leave sufficient space |
| 2 | Go to /parabank/billpay.htm | `page.goto("/parabank/billpay.htm")` | /parabank/billpay.htm loads without errors. | Accessibility (serious): Elements must meet minimum color contrast ratio thresholds; Accessibility (critical): Form elements must have labels; Accessibility (critical): Select element must have an accessible name |

## Details

```text
Ensure the contrast between foreground and background colors meets WCAG 2 AA minimum contrast ratio thresholds
WCAG: wcag2aa, wcag143
Help: https://dequeuniversity.com/rules/axe/4.14/color-contrast?application=axeAPI
Elements:
  .caption: Fix any of the following:   Element has insufficient color contrast of 3.84 (foreground color: #828282, background color: #ffffff, font size: 9.8pt (13px), font weight: normal). Expected contrast ratio of 4.5:1
  tr:nth-child(1) > td[width="30%"][align="right"] > b: Fix any of the following:   Element has insufficient color contrast of 3.56 (foreground color: #5f7a77, background color: #d5e2ff, font size: 9.8pt (13px), font weight: bold). Expected contrast ratio of 4.5:1
  tr:nth-child(2) > td[width="30%"][align="right"] > b: Fix any of the following:   Element has insufficient color contrast of 3.56 (foreground color: #5f7a77, background color: #d5e2ff, font size: 9.8pt (13px), font weight: bold). Expected contrast ratio of 4.5:1
  tr:nth-child(3) > td[width="30%"][align="right"] > b: Fix any of the following:   Element has insufficient color contrast of 3.56 (foreground color: #5f7a77, background color: #d5e2ff, font size: 9.8pt (13px), font weight: bold). Expected contrast ratio of 4.5:1
  tr:nth-child(4) > td[width="30%"][align="right"] > b: Fix any of the following:   Element has insufficient color contrast of 3.56 (foreground color: #5f7a77, background color: #d5e2ff, font size: 9.8pt (13px), font weight: bold). Expected contrast ratio of 4.5:1
```

## Evidence

Paths are relative to the run folder.

- **Screenshot:** `sessions/bank-accessibility/screenshots/fp-2c00de7a.png`
- **Playwright trace:** `sessions/bank-accessibility/trace.zip`
- **Network log (HAR):** `sessions/bank-accessibility/network.har`
- **Session log:** `sessions/bank-accessibility/session.log`

**Application state when found**

- cookies: JSESSIONID

**Network during the step**

```text
GET /parabank/billpay.htm → 200 75 ms
GET /parabank/template.css → 200 13 ms
GET /parabank/style.css → 200 14 ms
GET /parabank/webjars/jquery/4.1.0/jquery.min.js → 200 18 ms
GET /parabank/images/clear.gif → 200 28 ms
GET /parabank/images/logo.gif → 200 33 ms
GET /parabank/images/main-bg.gif → 200 24 ms
GET /parabank/images/topbg.gif → 200 27 ms
GET /parabank/images/header-customer.jpg → 200 33 ms
GET /parabank/images/bullet-hover.gif → 200 33 ms
GET /parabank/images/bullet-normal.gif → 200 35 ms
GET /parabank/images/home-normal.gif → 200 42 ms
GET /parabank/images/aboutus-normal.gif → 200 53 ms
GET /parabank/images/contact-normal.gif → 200 55 ms
GET /parabank/images/bodybg.gif → 200 60 ms
GET /parabank/images/bullet2-normal.gif → 200 60 ms
GET /parabank/images/sky-color-bg.gif → 200 63 ms
GET /parabank/images/footerbg.gif → 200 68 ms
GET /parabank/images/button-bgr.png → 200 68 ms
```
