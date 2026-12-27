# Defect candidate: Uncaught ReferenceError: error is not defined

| Field | Value |
|---|---|
| **ID** | fp-ff90ca0b |
| **Severity** | Medium |
| **Status** | Candidate: confirmed by a deterministic check |
| **Target** | ParaBank demo bank |
| **Page** | http://localhost:8080/parabank/openaccount.htm |
| **Found by** | page-errors check, charter bank-loan-request-limits |
| **Business rule broken** | Pages work without script errors. |
| **Expected** | Opens /parabank/openaccount.htm without errors. |
| **Actual** | Server error 500 on GET /parabank/services_proxy/bank/customers/12212/accounts; Uncaught ReferenceError: error is not defined |

## Steps to reproduce

| # | Step | Playwright | Expected | Actual |
|---|---|---|---|---|
| 1 | Enter "10" in the field | `page.locator("#amount").fill("10")` | The field accepts "10", or rejects it with a clear message. | No errors; now on /parabank/requestloan.htm ("ParaBank \| Loan Request"). |
| 2 | Enter "10" in the field | `page.locator("#downPayment").fill("10")` | The field accepts "10", or rejects it with a clear message. | No errors; now on /parabank/requestloan.htm ("ParaBank \| Loan Request"). |
| 3 | Click the "Apply Now" button | `page.get_by_role("button", name="Apply Now", exact=True).click()` | The form is submitted: the page shows the result, or a clear message if the input is not valid, with no errors. | No errors; now on /parabank/requestloan.htm ("ParaBank \| Loan Request"). |
| 4 | Click the "Site Map" link | `page.get_by_role("link", name="Site Map", exact=True).click()` | Opens /parabank/sitemap.htm without errors. | Opened /parabank/sitemap.htm. |
| 5 | Go to /parabank/requestloan.htm | `page.goto("/parabank/requestloan.htm")` | /parabank/requestloan.htm loads without errors. | No errors; now on /parabank/requestloan.htm ("ParaBank \| Loan Request"). |
| 6 | Enter "0" in the field | `page.locator("#amount").fill("0")` | The field accepts "0", or rejects it with a clear message. | No errors; now on /parabank/requestloan.htm ("ParaBank \| Loan Request"). |
| 7 | Enter "10" in the field | `page.locator("#downPayment").fill("10")` | The field accepts "10", or rejects it with a clear message. | No errors; now on /parabank/requestloan.htm ("ParaBank \| Loan Request"). |
| 8 | Click the "Apply Now" button | `page.get_by_role("button", name="Apply Now", exact=True).click()` | The form is submitted: the page shows the result, or a clear message if the input is not valid, with no errors. | Server error 500 on POST /parabank/services_proxy/bank/requestLoan |
| 9 | Click the "Find Transactions" link | `page.get_by_role("link", name="Find Transactions", exact=True).click()` | Opens /parabank/findtrans.htm without errors. | Opened /parabank/findtrans.htm. |
| 10 | Enter "10" in the field | `page.locator("#transactionId").fill("10")` | The field accepts "10", or rejects it with a clear message. | No errors; now on /parabank/findtrans.htm ("ParaBank \| Find Transactions"). |
| 11 | Enter "10" in the field | `page.locator("#transactionDate").fill("10")` | The field accepts "10", or rejects it with a clear message. | No errors; now on /parabank/findtrans.htm ("ParaBank \| Find Transactions"). |
| 12 | Enter "10" in the field | `page.locator("#fromDate").fill("10")` | The field accepts "10", or rejects it with a clear message. | No errors; now on /parabank/findtrans.htm ("ParaBank \| Find Transactions"). |
| 13 | Enter "10" in the field | `page.locator("#toDate").fill("10")` | The field accepts "10", or rejects it with a clear message. | No errors; now on /parabank/findtrans.htm ("ParaBank \| Find Transactions"). |
| 14 | Enter "10" in the field | `page.locator("#amount").fill("10")` | The field accepts "10", or rejects it with a clear message. | No errors; now on /parabank/findtrans.htm ("ParaBank \| Find Transactions"). |
| 15 | Click the element | `page.locator("#findByDateRange").click()` | The form is submitted: the page shows the result, or a clear message if the input is not valid, with no errors. | No errors; now on /parabank/findtrans.htm ("ParaBank \| Find Transactions"). |
| 16 | Enter "10" in the field | `page.locator("#transactionId").fill("10")` | The field accepts "10", or rejects it with a clear message. | No errors; now on /parabank/findtrans.htm ("ParaBank \| Find Transactions"). |
| 17 | Enter "10" in the field | `page.locator("#transactionDate").fill("10")` | The field accepts "10", or rejects it with a clear message. | No errors; now on /parabank/findtrans.htm ("ParaBank \| Find Transactions"). |
| 18 | Enter "10" in the field | `page.locator("#fromDate").fill("10")` | The field accepts "10", or rejects it with a clear message. | No errors; now on /parabank/findtrans.htm ("ParaBank \| Find Transactions"). |
| 19 | Enter "10" in the field | `page.locator("#toDate").fill("10")` | The field accepts "10", or rejects it with a clear message. | No errors; now on /parabank/findtrans.htm ("ParaBank \| Find Transactions"). |
| 20 | Enter "-1" in the field | `page.locator("#amount").fill("-1")` | The field accepts "-1", or rejects it with a clear message. | No errors; now on /parabank/findtrans.htm ("ParaBank \| Find Transactions"). |
| 21 | Click the element | `page.locator("#findByAmount").click()` | The form is submitted: the page shows the result, or a clear message if the input is not valid, with no errors. | No errors; now on /parabank/findtrans.htm ("ParaBank \| Find Transactions"). |
| 22 | Click the "about" link | `page.get_by_role("link", name="about", exact=True).click()` | Opens /parabank/about.htm without errors. | Opened /parabank/about.htm. |
| 23 | Go to /parabank/requestloan.htm | `page.goto("/parabank/requestloan.htm")` | /parabank/requestloan.htm loads without errors. | No errors; now on /parabank/requestloan.htm ("ParaBank \| Loan Request"). |
| 24 | Click the "Request Loan" link | `page.get_by_role("link", name="Request Loan", exact=True).click()` | Opens /parabank/requestloan.htm without errors. | Opened /parabank/requestloan.htm. |
| 25 | Enter "10.999" in the field | `page.locator("#amount").fill("10.999")` | The field accepts "10.999", or rejects it with a clear message. | No errors; now on /parabank/requestloan.htm ("ParaBank \| Loan Request"). |
| 26 | Enter "10" in the field | `page.locator("#downPayment").fill("10")` | The field accepts "10", or rejects it with a clear message. | No errors; now on /parabank/requestloan.htm ("ParaBank \| Loan Request"). |
| 27 | Click the "Apply Now" button | `page.get_by_role("button", name="Apply Now", exact=True).click()` | The form is submitted: the page shows the result, or a clear message if the input is not valid, with no errors. | No errors; now on /parabank/requestloan.htm ("ParaBank \| Loan Request"). |
| 28 | Click the "contact" link | `page.get_by_role("link", name="contact", exact=True).click()` | Opens /parabank/contact.htm without errors. | Opened /parabank/contact.htm. |
| 29 | Go to /parabank/requestloan.htm | `page.goto("/parabank/requestloan.htm")` | /parabank/requestloan.htm loads without errors. | Server error 500 on GET /parabank/requestloan.htm |
| 30 | Click the "home" link | `page.get_by_role("link", name="home", exact=True).click()` | Opens /parabank/index.htm without errors. | Opened /parabank/index.htm. |
| 31 | Go to /parabank/requestloan.htm | `page.goto("/parabank/requestloan.htm")` | /parabank/requestloan.htm loads without errors. | No errors; now on /parabank/requestloan.htm ("ParaBank \| Error"). |
| 32 | Go to /parabank/requestloan.htm | `page.goto("/parabank/requestloan.htm")` | /parabank/requestloan.htm loads without errors. | No errors; now on /parabank/requestloan.htm ("ParaBank \| Error"). |
| 33 | Click the "Transfer Funds" link | `page.get_by_role("link", name="Transfer Funds", exact=True).click()` | Opens /parabank/transfer.htm without errors. | Server error 500 on GET /parabank/transfer.htm |
| 34 | Click the element | `page.locator("a >> nth=20").click()` | Opens /parabank/services.htm without errors. | Opened /parabank/services.htm. |
| 35 | Go to /parabank/requestloan.htm | `page.goto("/parabank/requestloan.htm")` | /parabank/requestloan.htm loads without errors. | No errors; now on /parabank/requestloan.htm ("ParaBank \| Error"). |
| 36 | Click the "Bill Pay" link | `page.get_by_role("link", name="Bill Pay", exact=True).click()` | Opens /parabank/billpay.htm without errors. | Server error 500 on GET /parabank/billpay.htm |
| 37 | Click the "Open New Account" link | `page.get_by_role("link", name="Open New Account", exact=True).click()` | Opens /parabank/openaccount.htm without errors. | Server error 500 on GET /parabank/services_proxy/bank/customers/12212/accounts; Uncaught ReferenceError: error is not defined |

## Details

```text
ReferenceError: error is not defined
    at showError (http://localhost:8080/parabank/openaccount.htm:149:26)
    at Object.error (http://localhost:8080/parabank/openaccount.htm:166:6)
    at c (http://localhost:8080/parabank/webjars/jquery/4.1.0/jquery.min.js:2:23096)
    at Object.fireWith [as rejectWith] (http://localhost:8080/parabank/webjars/jquery/4.1.0/jquery.min.js:2:23858)
    at j (http://localhost:8080/parabank/webjars/jquery/4.1.0/jquery.min.js:2:69898)
    at XMLHttpRequest.<anonymous> (http://localhost:8080/parabank/webjars/jquery/4.1.0/jquery.min.js:2:72422)
```

## Evidence

Paths are relative to the run folder.

- **Screenshot:** `sessions/bank-loan-request-limits/screenshots/fp-ff90ca0b.png`
- **Playwright trace:** `sessions/bank-loan-request-limits/trace.zip`
- **Network log (HAR):** `sessions/bank-loan-request-limits/network.har`
- **Session log:** `sessions/bank-loan-request-limits/session.log`

**Application state when found**

- cookies: JSESSIONID

**Network during the step**

```text
GET /parabank/images/bullet2-hover.gif → 200 10 ms
GET /parabank/openaccount.htm → 200 32 ms
GET /parabank/template.css → 200 10 ms
GET /parabank/style.css → 200 12 ms
GET /parabank/webjars/jquery/4.1.0/jquery.min.js → 200 15 ms
GET /parabank/images/clear.gif → 200 29 ms
GET /parabank/images/logo.gif → 200 36 ms
GET /parabank/images/main-bg.gif → 200 24 ms
GET /parabank/images/topbg.gif → 200 26 ms
GET /parabank/images/header-customer.jpg → 200 31 ms
GET /parabank/images/bullet-normal.gif → 200 32 ms
GET /parabank/images/bullet-hover.gif → 200 30 ms
GET /parabank/images/home-normal.gif → 200 37 ms
GET /parabank/images/aboutus-normal.gif → 200 42 ms
GET /parabank/images/contact-normal.gif → 200 44 ms
GET /parabank/images/bodybg.gif → 200 51 ms
GET /parabank/images/bullet2-normal.gif → 200 57 ms
GET /parabank/images/sky-color-bg.gif → 200 58 ms
GET /parabank/images/footerbg.gif → 200 61 ms
GET /parabank/images/button-bgr.png → 200 63 ms
GET /parabank/services_proxy/bank/customers/12212/accounts → 500 142 ms
```

**Console during the step**

```text
[error] Failed to load resource: the server responded with a status of 500 ()
[page error] ReferenceError: error is not defined
```
