# Defect candidate: Transfer Funds accepts a negative amount and confirms the transfer as complete

| Field | Value |
|---|---|
| **ID** | fp-4bdc7f0b |
| **Severity** | High |
| **Status** | Candidate: AI judgement, needs human review |
| **Target** | ParaBank demo bank |
| **Page** | https://parabank.parasoft.com/parabank/transfer.htm |
| **Found by** | ai-judge check, charter bank-transfer-boundaries |
| **Business rule broken** | Only an amount above zero can be transferred or paid. |
| **Expected** | The transfer is refused with a clear message that the amount must be above zero, the typed -1 is kept, and no money moves. |
| **Actual** | The bank accepted the amount -1 and showed "Transfer Complete! -$1.00 has been transferred from account #14676 to account #14676." No error message appeared. |
| **Hypothesis** | A negative amount (-1) may be accepted as a transfer |
| **Test pack** | TRF-07 Attempt negative-value transfer: It is refused with a clear message. No money moves in either direction. |

## Steps to reproduce

| # | Step | Playwright | Expected | Actual |
|---|---|---|---|---|
| 1 | Enter "-1" in the field | `page.locator("#amount").fill("-1")` | The field may hold the typed value, but on submission the bank refuses it with a clear message that the amount must be above zero, keeps what was typed, and moves no money. | The amount field was filled with -1. The page stayed on the Transfer Funds form with no message, no error and no change in application state. The form has not been submitted yet. |
| 2 | Click the "Transfer" button | `page.get_by_role("button", name="Transfer", exact=True).click()` | The transfer is refused with a clear message that the amount must be above zero, the typed -1 is kept, and no money moves. | The bank accepted the amount -1 and showed "Transfer Complete! -$1.00 has been transferred from account #14676 to account #14676." No error message appeared. |

## Details

```text
On Transfer Funds, submitting the amount -1 from account #14676 to account #14676 shows "Transfer Complete! -$1.00 has been transferred". Expected: the transfer is refused with a clear message that the amount must be above zero, and the typed value is kept. Risk: between two different accounts, a negative transfer could move money in the wrong direction or record a false transaction. That effect was not checked in this step, because both accounts were the same and no balances were viewed.

Hypothesis: A negative amount (-1) may be accepted as a transfer
Test pack: TRF-07 Attempt negative-value transfer. Expected result: It is refused with a clear message. No money moves in either direction.
Expected: The transfer is refused with a clear message that the amount must be above zero, the typed -1 is kept, and no money moves.
Actual: The bank accepted the amount -1 and showed "Transfer Complete! -$1.00 has been transferred from account #14676 to account #14676." No error message appeared.
Judged by Claude: confirm before filing.
```

## Evidence

Paths are relative to the run folder.

- **Screenshot:** `sessions/bank-transfer-boundaries/screenshots/fp-4bdc7f0b.png`
- **Playwright trace:** `sessions/bank-transfer-boundaries/trace.zip`
- **Network log (HAR):** `sessions/bank-transfer-boundaries/network.har`
- **Session log:** `sessions/bank-transfer-boundaries/session.log`

**Application state when found**

- cookies: JSESSIONID, cf_clearance

**Network during the step**

```text
POST /parabank/services_proxy/bank/transfer → 200 324 ms
```
