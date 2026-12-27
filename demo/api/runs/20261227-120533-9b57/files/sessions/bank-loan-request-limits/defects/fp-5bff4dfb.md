# Defect candidate: Loan request with a negative down payment is approved and credits the source account

| Field | Value |
|---|---|
| **ID** | fp-5bff4dfb |
| **Severity** | Critical |
| **Status** | Candidate: AI judgement, needs human review |
| **Target** | ParaBank demo bank |
| **Page** | http://localhost:8080/parabank/requestloan.htm |
| **Found by** | ai-judge check, charter bank-loan-request-limits |
| **Business rule broken** | FI07: A negative amount is rejected. |
| **Expected** | The request is refused with a clear message about the negative down payment, no loan account is opened, account 12345 stays at -$2300.00 and nothing is added to its history. |
| **Actual** | The loan request for $1,000 with a -$100 down payment was approved and new loan account 13566 was reported. Account 12345 rose from -$2300.00 to -$2200.00, and a Debit of -$100.00 was recorded in its history. No error message was shown. |
| **Hypothesis** | A negative down payment (-100) may be accepted on an otherwise valid loan and add money to the source account. |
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

## Details

```text
On the Request Loan page, a request for a $1,000 loan with a down payment of -100 from account 12345 was approved and opened loan account 13566. The down payment was recorded as a Debit of -$100.00 in account 12345, so its balance rose from -$2300.00 to -$2200.00 instead of staying unchanged. A customer can add money to their own account by entering a negative down payment. Expected: the request is refused with a clear message, no loan account is opened, and no balance or history changes.

Hypothesis: A negative down payment (-100) may be accepted on an otherwise valid loan and add money to the source account.
Test pack: LOAN-03 Explore different down-payment values. Expected result: Decisions are consistent. A larger down payment never makes approval harder.
Expected: The request is refused with a clear message about the negative down payment, no loan account is opened, account 12345 stays at -$2300.00 and nothing is added to its history.
Actual: The loan request for $1,000 with a -$100 down payment was approved and new loan account 13566 was reported. Account 12345 rose from -$2300.00 to -$2200.00, and a Debit of -$100.00 was recorded in its history. No error message was shown.
Judged by Claude: confirm before filing.
```

## Evidence

Paths are relative to the run folder.

- **Screenshot:** `sessions/bank-loan-request-limits/screenshots/fp-5bff4dfb.png`
- **Playwright trace:** `sessions/bank-loan-request-limits/trace.zip`
- **Network log (HAR):** `sessions/bank-loan-request-limits/network.har`
- **Session log:** `sessions/bank-loan-request-limits/session.log`

**Application state when found**

- accounts: 12345 -$2200.00; 12456 $10.45; 12567 $100.00; 12678 -$100.00; 12789 $100.00; 12900 $0.00; 13011 $100.00; 13122 $1100.00; 13233 $100.00; 13344 $1231.10; 54321 $1351.12
- transactions since the start: Debit -$100.00 in 12345
- cookies: JSESSIONID

**Network during the step**

```text
POST /parabank/services_proxy/bank/requestLoan → 200 892 ms
```
