# Defect candidate: Accessibility (critical): Select element must have an accessible name

| Field | Value |
|---|---|
| **ID** | fp-bdde27dc |
| **Severity** | High |
| **Status** | Candidate: confirmed by a deterministic check |
| **Target** | ParaBank demo bank |
| **Page** | http://localhost:8080/parabank/findtrans.htm |
| **Found by** | accessibility check, charter bank-accessibility |
| **Business rule broken** | Every page and form meets WCAG 2.2 AA. |
| **Expected** | Opens /parabank/findtrans.htm without errors. |
| **Actual** | Accessibility (critical): Form elements must have labels; Accessibility (critical): Select element must have an accessible name |

## Steps to reproduce

| # | Step | Playwright | Expected | Actual |
|---|---|---|---|---|
| 1 | Click the "12789" link | `page.get_by_role("link", name="12789", exact=True).click()` | Opens /parabank/activity.htm without errors. | Accessibility (serious): Elements must meet minimum color contrast ratio thresholds; Accessibility (critical): Select element must have an accessible name; Accessibility (serious): All touch targets must be 24px large, or leave sufficient space |
| 2 | Go to /parabank/billpay.htm | `page.goto("/parabank/billpay.htm")` | /parabank/billpay.htm loads without errors. | Accessibility (serious): Elements must meet minimum color contrast ratio thresholds; Accessibility (critical): Form elements must have labels; Accessibility (critical): Select element must have an accessible name |
| 3 | Click the "about" link | `page.get_by_role("link", name="about", exact=True).click()` | Opens /parabank/about.htm without errors. | Opened /parabank/about.htm. |
| 4 | Click the element | `page.locator("a >> nth=3").click()` | Opens /parabank/services.htm without errors. | Accessibility (serious): Elements must meet minimum color contrast ratio thresholds |
| 5 | Go to /parabank/overview.htm | `page.goto("/parabank/overview.htm")` | /parabank/overview.htm loads without errors. | No errors; now on /parabank/overview.htm ("ParaBank \| Accounts Overview"). |
| 6 | Click the "Contact Us" link | `page.get_by_role("link", name="Contact Us", exact=True).click()` | Opens /parabank/contact.htm without errors. | Accessibility (serious): Elements must meet minimum color contrast ratio thresholds; Accessibility (critical): Form elements must have labels |
| 7 | Click the "Request Loan" link | `page.get_by_role("link", name="Request Loan", exact=True).click()` | Opens /parabank/requestloan.htm without errors. | Accessibility (serious): Elements must meet minimum color contrast ratio thresholds; Accessibility (critical): Form elements must have labels; Accessibility (critical): Select element must have an accessible name |
| 8 | Click the "home" link | `page.get_by_role("link", name="home", exact=True).click()` | Opens /parabank/index.htm without errors. | Accessibility (serious): Elements must meet minimum color contrast ratio thresholds; Accessibility (serious): All touch targets must be 24px large, or leave sufficient space |
| 9 | Click the "Find Transactions" link | `page.get_by_role("link", name="Find Transactions", exact=True).click()` | Opens /parabank/findtrans.htm without errors. | Accessibility (critical): Form elements must have labels; Accessibility (critical): Select element must have an accessible name |

## Details

```text
Ensure select element has an accessible name
WCAG: wcag2a, wcag412
Help: https://dequeuniversity.com/rules/axe/4.14/select-name?application=axeAPI
Elements:
  #accountId: Fix any of the following:   Element does not have an implicit (wrapped) <label>   Element does not have an explicit <label>   aria-label attribute does not exist or is empty   aria-labelledby attribute does not exist, references elements that do not exist or references elements that are empty   Element has no title attribute   Element's default semantics were not overridden with role="none" or role="presentation"
```

## Evidence

Paths are relative to the run folder.

- **Screenshot:** `sessions/bank-accessibility/screenshots/fp-bdde27dc.png`
- **Playwright trace:** `sessions/bank-accessibility/trace.zip`
- **Network log (HAR):** `sessions/bank-accessibility/network.har`
- **Session log:** `sessions/bank-accessibility/session.log`

**Application state when found**

- cookies: JSESSIONID

**Network during the step**

```text
GET /parabank/images/bullet2-hover.gif → 200 12 ms
GET /parabank/findtrans.htm → 200 145 ms
GET /parabank/template.css → 200 10 ms
GET /parabank/style.css → 200 11 ms
GET /parabank/webjars/jquery/4.1.0/jquery.min.js → 200 15 ms
GET /parabank/images/clear.gif → 200 24 ms
GET /parabank/images/logo.gif → 200 32 ms
GET /parabank/images/main-bg.gif → 200 17 ms
GET /parabank/images/topbg.gif → 200 20 ms
GET /parabank/images/bullet-hover.gif → 200 26 ms
GET /parabank/images/header-customer.jpg → 200 26 ms
GET /parabank/images/bullet-normal.gif → 200 29 ms
GET /parabank/images/home-normal.gif → 200 36 ms
GET /parabank/images/aboutus-normal.gif → 200 42 ms
GET /parabank/images/contact-normal.gif → 200 42 ms
GET /parabank/images/bodybg.gif → 200 45 ms
GET /parabank/images/sky-color-bg.gif → 200 53 ms
GET /parabank/images/bullet2-normal.gif → 200 54 ms
GET /parabank/images/button-bgr.png → 200 54 ms
GET /parabank/images/footerbg.gif → 200 58 ms
```
