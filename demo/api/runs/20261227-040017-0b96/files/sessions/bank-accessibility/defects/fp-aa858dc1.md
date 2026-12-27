# Defect candidate: Accessibility (serious): All touch targets must be 24px large, or leave sufficient space

| Field | Value |
|---|---|
| **ID** | fp-aa858dc1 |
| **Severity** | Medium |
| **Status** | Candidate: confirmed by a deterministic check |
| **Target** | ParaBank demo bank |
| **Page** | http://localhost:8080/parabank/sitemap.htm |
| **Found by** | accessibility check, charter bank-accessibility |
| **Business rule broken** | Every page and form meets WCAG 2.2 AA. |
| **Expected** | Opens /parabank/sitemap.htm without errors. |
| **Actual** | Accessibility (serious): All touch targets must be 24px large, or leave sufficient space |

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
| 10 | Click the "Bill Pay" link | `page.get_by_role("link", name="Bill Pay", exact=True).click()` | Opens /parabank/billpay.htm without errors. | Opened /parabank/billpay.htm. |
| 11 | Go to /parabank/billpay.htm | `page.goto("/parabank/billpay.htm")` | /parabank/billpay.htm loads without errors. | No errors; now on /parabank/billpay.htm ("ParaBank \| Bill Pay"). |
| 12 | Enter "Test Buyer" in the "payee.name" field | `page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("Test Buyer")` | The field accepts "Test Buyer", or rejects it with a clear message. | No errors; now on /parabank/billpay.htm ("ParaBank \| Bill Pay"). |
| 13 | Enter "Test" in the "payee.address.street" field | `page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("Test")` | The field accepts "Test", or rejects it with a clear message. | No errors; now on /parabank/billpay.htm ("ParaBank \| Bill Pay"). |
| 14 | Enter "Test" in the "payee.address.city" field | `page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("Test")` | The field accepts "Test", or rejects it with a clear message. | No errors; now on /parabank/billpay.htm ("ParaBank \| Bill Pay"). |
| 15 | Enter "Test" in the "payee.address.state" field | `page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("Test")` | The field accepts "Test", or rejects it with a clear message. | No errors; now on /parabank/billpay.htm ("ParaBank \| Bill Pay"). |
| 16 | Enter "Test" in the "payee.address.zipCode" field | `page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("Test")` | The field accepts "Test", or rejects it with a clear message. | No errors; now on /parabank/billpay.htm ("ParaBank \| Bill Pay"). |
| 17 | Enter "Test" in the field | `page.locator("#\\31 44631e5-efd7-4c84-ac72-bcc7a54e18d4").fill("Test")` | The field accepts "Test", or rejects it with a clear message. | No errors; now on /parabank/billpay.htm ("ParaBank \| Bill Pay"). |
| 18 | Enter "Test" in the "payee.accountNumber" field | `page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("Test")` | The field accepts "Test", or rejects it with a clear message. | No errors; now on /parabank/billpay.htm ("ParaBank \| Bill Pay"). |
| 19 | Enter "Test" in the "verifyAccount" field | `page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("Test")` | The field accepts "Test", or rejects it with a clear message. | No errors; now on /parabank/billpay.htm ("ParaBank \| Bill Pay"). |
| 20 | Enter "Test" in the "amount" field | `page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("Test")` | The field accepts "Test", or rejects it with a clear message. | No errors; now on /parabank/billpay.htm ("ParaBank \| Bill Pay"). |
| 21 | Click the "Send Payment" button | `page.get_by_role("button", name="Send Payment", exact=True).click()` | The form is submitted: the page shows the result, or a clear message if the input is not valid, with no errors. | No errors; now on /parabank/billpay.htm ("ParaBank \| Bill Pay"). |
| 22 | Click the "Site Map" link | `page.get_by_role("link", name="Site Map", exact=True).click()` | Opens /parabank/sitemap.htm without errors. | Accessibility (serious): All touch targets must be 24px large, or leave sufficient space |

## Details

```text
Ensure touch targets have sufficient size and space
WCAG: wcag22aa, wcag258
Help: https://dequeuniversity.com/rules/axe/4.14/target-size?application=axeAPI
Elements:
  #headerPanel > .leftmenu > li:nth-child(2) > a[href$="about.htm"]: Fix any of the following:   Target has insufficient size (137px by 22px, should be at least 24px by 24px)   Target has insufficient space to its closest neighbors. Safe clickable space has a diameter of 22px instead of at least 24px.
  #headerPanel > .leftmenu > li:nth-child(3) > a[href$="services.htm"]: Fix any of the following:   Target has insufficient size (137px by 22px, should be at least 24px by 24px)   Target has insufficient space to its closest neighbors. Safe clickable space has a diameter of 22px instead of at least 24px.
  #headerPanel > .leftmenu > li:nth-child(4) > a: Fix any of the following:   Target has insufficient size (137px by 22px, should be at least 24px by 24px)   Target has insufficient space to its closest neighbors. Safe clickable space has a diameter of 22px instead of at least 24px.
  #headerPanel > .leftmenu > li:nth-child(5) > a: Fix any of the following:   Target has insufficient size (137px by 22px, should be at least 24px by 24px)   Target has insufficient space to its closest neighbors. Safe clickable space has a diameter of 22px instead of at least 24px.
  #headerPanel > .leftmenu > li:nth-child(6) > a[href$="admin.htm"]: Fix any of the following:   Target has insufficient size (137px by 22px, should be at least 24px by 24px)   Target has insufficient space to its closest neighbors. Safe clickable space has a diameter of 22px instead of at least 24px.
```

## Evidence

Paths are relative to the run folder.

- **Screenshot:** `sessions/bank-accessibility/screenshots/fp-aa858dc1.png`
- **Playwright trace:** `sessions/bank-accessibility/trace.zip`
- **Network log (HAR):** `sessions/bank-accessibility/network.har`
- **Session log:** `sessions/bank-accessibility/session.log`

**Application state when found**

- cookies: JSESSIONID

**Network during the step**

```text
GET /parabank/sitemap.htm → 200 117 ms
GET /parabank/template.css → 200 16 ms
GET /parabank/style.css → 200 17 ms
GET /parabank/webjars/jquery/4.1.0/jquery.min.js → 200 15 ms
GET /parabank/images/clear.gif → 200 35 ms
GET /parabank/images/main-bg.gif → 200 25 ms
GET /parabank/images/logo.gif → 200 50 ms
GET /parabank/images/topbg.gif → 200 28 ms
GET /parabank/images/header-customer.jpg → 200 29 ms
GET /parabank/images/bullet-hover.gif → 200 34 ms
GET /parabank/images/bullet-normal.gif → 200 45 ms
GET /parabank/images/home-normal.gif → 200 57 ms
GET /parabank/images/aboutus-normal.gif → 200 58 ms
GET /parabank/images/bodybg.gif → 200 60 ms
GET /parabank/images/contact-normal.gif → 200 60 ms
GET /parabank/images/bullet2-normal.gif → 200 61 ms
GET /parabank/images/footerbg.gif → 200 65 ms
```
