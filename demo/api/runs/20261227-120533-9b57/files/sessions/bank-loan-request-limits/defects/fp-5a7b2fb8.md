# Defect candidate: Loan request with a blank down payment shows an internal error instead of a validation message

| Field | Value |
|---|---|
| **ID** | fp-5a7b2fb8 |
| **Severity** | Medium |
| **Status** | Candidate: AI judgement, needs human review |
| **Target** | ParaBank demo bank |
| **Page** | http://localhost:8080/parabank/requestloan.htm |
| **Found by** | ai-judge check, charter bank-loan-request-limits |
| **Business rule broken** | Invalid input is rejected with a clear message, and what the customer typed is kept. |
| **Expected** | The request is refused with a clear message that a down payment is required, the typed loan amount is kept, no loan account is created, no balance changes and no server error appears. |
| **Actual** | The form was replaced by "Error! An internal error has occurred and has been logged." The request POST /parabank/services_proxy/bank/requestLoan answered 400. No message mentioned the down payment, and the loan form with the typed amount was no longer shown. No loan account was created and no balance changed. |
| **Hypothesis** | A loan request with a blank down payment may cause a server error or be processed instead of being refused with a clear message. |
| **Test pack** | LOAN-03 Explore different down-payment values: Decisions are consistent. A larger down payment never makes approval harder. |

## Steps to reproduce

| # | Step | Playwright | Expected | Actual |
|---|---|---|---|---|
| 1 | Enter "-100" in the field | `page.locator("#amount").fill("-100")` | The field takes the text, and on submission the application refuses the amount with a clear message, creates no loan account and changes no balance. | The Loan Amount field was filled with -100. The page stayed on the loan request form with no error, no reported problems and no change to any balance, account or transaction. The form has not been submitted yet. |
| 2 | Enter "0" in the field | `page.locator("#downPayment").fill("0")` | The field accepts 0, and on submission the loan of -100 is refused with a clear message, with no loan account created and no balance changed. | The Down Payment field was filled with 0 and the page stayed on the Request Loan form. No message, error or state change appeared, and the loan request has not been submitted yet. |
| 3 | Click the "Apply Now" button | `page.get_by_role("button", name="Apply Now", exact=True).click()` | The request is refused with a clear message that the amount must be above zero, no loan account is created, no balance changes and there is no server error. | After clicking Apply Now, the page still shows the empty-looking loan form with the same visible text as before. There is no approval, no refusal and no error message. The application state reports no changes: no new loan account, no balance change and no new transaction. No server error or script error was reported. |
| 4 | Click the "Accounts Overview" link | `page.get_by_role("link", name="Accounts Overview", exact=True).click()` | The overview lists the same 11 accounts as the loan form, with no new loan account, unchanged balances and a total equal to their sum. | The overview lists the same 11 accounts as the loan form, from 12345 to 54321, with no new loan account. The balances add up to $1692.67, which is the total shown. The application state shows the same balances and no transactions since the start. |
| 5 | Click the "Request Loan" link | `page.get_by_role("link", name="Request Loan", exact=True).click()` | The Request Loan page opens without a server error and shows empty loan amount and down payment fields and a list of accounts to pay from. | The Request Loan page opened at /parabank/requestloan.htm with the heading "Apply for a Loan", Loan Amount and Down Payment fields, and a From account list of all 11 accounts (12345 to 54321). No server error was shown and no application state changed. |
| 6 | Enter "1000" in the field | `page.locator("#amount").fill("1000")` | The field accepts 1000 and nothing is submitted; once the form is sent with a down payment of -100, the request is refused with a clear message and no balance changes. | The loan amount field was filled with 1000 without any error. The page stayed on the loan request form, nothing was submitted, and no balance or transaction changed. |
| 7 | Enter "-100" in the field | `page.locator("#downPayment").fill("-100")` | The field keeps the typed value, and on submission the bank refuses the negative down payment with a clear message, opens no loan account and changes no balance. | The Down Payment field was filled with -100. The page stayed on the loan request form with no message, no error, and no change to any balance, account or transaction. |
| 8 | Click the "Apply Now" button | `page.get_by_role("button", name="Apply Now", exact=True).click()` | The request is refused with a clear message about the negative down payment, no loan account is opened, account 12345 stays at -$2300.00 and nothing is added to its history. | The loan request for $1,000 with a -$100 down payment was approved and new loan account 13566 was reported. Account 12345 rose from -$2300.00 to -$2200.00, and a Debit of -$100.00 was recorded in its history. No error message was shown. |
| 9 | Click the "Request Loan" link | `page.get_by_role("link", name="Request Loan", exact=True).click()` | The loan request form opens with empty loan amount and down payment fields and a list of the customer's accounts, with no server error. | The Request Loan link opened the Apply for a Loan form, with Loan Amount and Down Payment fields showing no values and a From account list of 12 accounts, including the newly created loan account 13566. No server error appeared and the application state did not change. |
| 10 | Enter "999999999" in the field | `page.locator("#amount").fill("999999999")` | The field accepts the typed value, and once submitted the loan is refused with a clear message, with no new account and no balance change. | The Loan Amount field was filled with 999999999. The page stayed on the Request Loan form, with no message, no error, and no change to accounts or balances. The form has not been submitted yet. |
| 11 | Enter "0" in the field | `page.locator("#downPayment").fill("0")` | The field accepts 0 and the loan amount stays 999999999; once submitted, the loan is refused with a clear message, no account is created and no balance changes. | The down payment field was filled with 0 without any error. The page stayed on the Request Loan form, the form was not submitted, and no balances or transactions changed. The visible text does not show field values, so the loan amount of 999999999 could not be read back from it. |
| 12 | Click the "Apply Now" button | `page.get_by_role("button", name="Apply Now", exact=True).click()` | The loan is refused with a clear message, no loan account is created, no balance changes, and there is no server error. | The page showed "Loan Request Processed" with Status: Denied and the message "We cannot grant a loan in that amount with your available funds." No server error appeared, no new loan account was shown, and the application state reported no changes. |
| 13 | Click the "Request Loan" link | `page.get_by_role("link", name="Request Loan", exact=True).click()` | The Request Loan form opens without errors, with an empty down payment field, and no balance changes. | The Request Loan link opened a fresh Apply for a Loan form with Loan Amount, Down Payment and From account # fields. The earlier Denied result is gone, no error is shown, and no balance changed. |
| 14 | Enter "100" in the field | `page.locator("#amount").fill("100")` | The field accepts 100 and the down payment stays blank. When submitted, the form should ask for a down payment in a clear message, keep the 100, open no loan account and change no balance. | The Loan Amount field was filled with 100 without any error. The page stayed on the Request Loan form, the visible text did not change, and no balances or transactions changed. The form has not been submitted yet. |
| 15 | Click the "Apply Now" button | `page.get_by_role("button", name="Apply Now", exact=True).click()` | The request is refused with a clear message that a down payment is required, the typed loan amount is kept, no loan account is created, no balance changes and no server error appears. | The form was replaced by "Error! An internal error has occurred and has been logged." The request POST /parabank/services_proxy/bank/requestLoan answered 400. No message mentioned the down payment, and the loan form with the typed amount was no longer shown. No loan account was created and no balance changed. |

## Details

```text
On Request Loan, enter a loan amount of 100, leave Down Payment blank and click Apply Now. Expected: a clear message that a down payment is required, with the typed loan amount kept. Actual: the form is replaced by "Error! An internal error has occurred and has been logged." and POST /parabank/services_proxy/bank/requestLoan answers 400. The customer is not told what to correct and the form is no longer shown. No loan was created and no balance changed.

Hypothesis: A loan request with a blank down payment may cause a server error or be processed instead of being refused with a clear message.
Test pack: LOAN-03 Explore different down-payment values. Expected result: Decisions are consistent. A larger down payment never makes approval harder.
Expected: The request is refused with a clear message that a down payment is required, the typed loan amount is kept, no loan account is created, no balance changes and no server error appears.
Actual: The form was replaced by "Error! An internal error has occurred and has been logged." The request POST /parabank/services_proxy/bank/requestLoan answered 400. No message mentioned the down payment, and the loan form with the typed amount was no longer shown. No loan account was created and no balance changed.
Judged by Claude: confirm before filing.
```

## Evidence

Paths are relative to the run folder.

- **Screenshot:** `sessions/bank-loan-request-limits/screenshots/fp-5a7b2fb8.png`
- **Playwright trace:** `sessions/bank-loan-request-limits/trace.zip`
- **Network log (HAR):** `sessions/bank-loan-request-limits/network.har`
- **Session log:** `sessions/bank-loan-request-limits/session.log`

**Application state when found**

- accounts: 12345 -$2200.00; 12456 $10.45; 12567 $100.00; 12678 -$100.00; 12789 $100.00; 12900 $0.00; 13011 $100.00; 13122 $1100.00; 13233 $100.00; 13344 $1231.10; 54321 $1351.12
- transactions since the start: Debit -$100.00 in 12345
- cookies: JSESSIONID

**Network during the step**

```text
POST /parabank/services_proxy/bank/requestLoan → 400 462 ms
```

**Console during the step**

```text
[error] Failed to load resource: the server responded with a status of 400 ()
```
