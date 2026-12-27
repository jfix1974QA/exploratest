# Defect candidate: Accessibility (critical): Form elements must have labels

| Field | Value |
|---|---|
| **ID** | fp-beef0d5c |
| **Severity** | High |
| **Status** | Candidate: confirmed by a deterministic check |
| **Target** | ParaBank demo bank |
| **Page** | http://localhost:8080/parabank/contact.htm |
| **Found by** | accessibility check, charter bank-accessibility |
| **Business rule broken** | Every page and form meets WCAG 2.2 AA. |
| **Expected** | Opens /parabank/contact.htm without errors. |
| **Actual** | Accessibility (serious): Elements must meet minimum color contrast ratio thresholds; Accessibility (critical): Form elements must have labels |

## Steps to reproduce

| # | Step | Playwright | Expected | Actual |
|---|---|---|---|---|
| 1 | Click the "12789" link | `page.get_by_role("link", name="12789", exact=True).click()` | Opens /parabank/activity.htm without errors. | Accessibility (serious): Elements must meet minimum color contrast ratio thresholds; Accessibility (critical): Select element must have an accessible name; Accessibility (serious): All touch targets must be 24px large, or leave sufficient space |
| 2 | Go to /parabank/billpay.htm | `page.goto("/parabank/billpay.htm")` | /parabank/billpay.htm loads without errors. | Accessibility (serious): Elements must meet minimum color contrast ratio thresholds; Accessibility (critical): Form elements must have labels; Accessibility (critical): Select element must have an accessible name |
| 3 | Click the "about" link | `page.get_by_role("link", name="about", exact=True).click()` | Opens /parabank/about.htm without errors. | Opened /parabank/about.htm. |
| 4 | Click the element | `page.locator("a >> nth=3").click()` | Opens /parabank/services.htm without errors. | Accessibility (serious): Elements must meet minimum color contrast ratio thresholds |
| 5 | Go to /parabank/overview.htm | `page.goto("/parabank/overview.htm")` | /parabank/overview.htm loads without errors. | No errors; now on /parabank/overview.htm ("ParaBank \| Accounts Overview"). |
| 6 | Click the "Contact Us" link | `page.get_by_role("link", name="Contact Us", exact=True).click()` | Opens /parabank/contact.htm without errors. | Accessibility (serious): Elements must meet minimum color contrast ratio thresholds; Accessibility (critical): Form elements must have labels |

## Details

```text
Ensure every form element has a label
WCAG: wcag2a, wcag412
Help: https://dequeuniversity.com/rules/axe/4.14/label?application=axeAPI
Elements:
  #name: Fix any of the following:   Element does not have an implicit (wrapped) <label>   Element does not have an explicit <label>   aria-label attribute does not exist or is empty   aria-labelledby attribute does not exist, references elements that do not exist or references elements that are empty   Element has no title attribute   Element has no placeholder attribute   Element's default semantics were not overridden with role="none" or role="presentation"
  #email: Fix any of the following:   Element does not have an implicit (wrapped) <label>   Element does not have an explicit <label>   aria-label attribute does not exist or is empty   aria-labelledby attribute does not exist, references elements that do not exist or references elements that are empty   Element has no title attribute   Element has no placeholder attribute   Element's default semantics were not overridden with role="none" or role="presentation"
  #phone: Fix any of the following:   Element does not have an implicit (wrapped) <label>   Element does not have an explicit <label>   aria-label attribute does not exist or is empty   aria-labelledby attribute does not exist, references elements that do not exist or references elements that are empty   Element has no title attribute   Element has no placeholder attribute   Element's default semantics were not overridden with role="none" or role="presentation"
  #message: Fix any of the following:   Element does not have an implicit (wrapped) <label>   Element does not have an explicit <label>   aria-label attribute does not exist or is empty   aria-labelledby attribute does not exist, references elements that do not exist or references elements that are empty   Element has no title attribute   Element has no placeholder attribute   Element's default semantics were not overridden with role="none" or role="presentation"
```

## Evidence

Paths are relative to the run folder.

- **Screenshot:** `sessions/bank-accessibility/screenshots/fp-beef0d5c.png`
- **Playwright trace:** `sessions/bank-accessibility/trace.zip`
- **Network log (HAR):** `sessions/bank-accessibility/network.har`
- **Session log:** `sessions/bank-accessibility/session.log`

**Application state when found**

- cookies: JSESSIONID

**Network during the step**

```text
GET /parabank/contact.htm → 200 29 ms
GET /parabank/template.css → 200 14 ms
GET /parabank/style.css → 200 16 ms
GET /parabank/webjars/jquery/4.1.0/jquery.min.js → 200 20 ms
GET /parabank/images/clear.gif → 200 31 ms
GET /parabank/images/logo.gif → 200 43 ms
GET /parabank/images/main-bg.gif → 200 17 ms
GET /parabank/images/topbg.gif → 200 19 ms
GET /parabank/images/header-customer.jpg → 200 32 ms
GET /parabank/images/bullet-hover.gif → 200 34 ms
GET /parabank/images/bullet-normal.gif → 200 40 ms
GET /parabank/images/home-normal.gif → 200 41 ms
GET /parabank/images/aboutus-normal.gif → 200 45 ms
GET /parabank/images/contact-normal.gif → 200 46 ms
GET /parabank/images/bodybg.gif → 200 53 ms
GET /parabank/images/bullet2-normal.gif → 200 54 ms
GET /parabank/images/sky-color-bg.gif → 200 58 ms
GET /parabank/images/footerbg.gif → 200 71 ms
GET /parabank/images/button-bgr.png → 200 78 ms
```
