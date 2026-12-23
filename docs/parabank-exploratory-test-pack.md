# ParaBank: Financial Services Exploratory Testing Pack

[← Back to the README](../README.md)

| | |
|---|---|
| **Application** | [ParaBank](https://parabank.parasoft.com/parabank/index.htm) |
| **Application type** | Online Retail Banking Simulator |
| **Testing approach** | Risk-based Exploratory Testing |
| **Testing style** | Manual, AI-assisted and automated |
| **Environment** | ParaBank demonstration environment |
| **Primary objective** | Assess the functional integrity, usability, security and reliability of key retail banking journeys |

**150 tests** in 13 sections. Expected results describe how a bank should behave. ParaBank is a practice site and may not meet them all: each difference is a finding to record.

## Contents

| Section | IDs | Tests |
|---|---|---:|
| [1. Customer Registration and Onboarding](#1-customer-registration-and-onboarding) | REG-01 to REG-08 | 8 |
| [2. Login and Authentication](#2-login-and-authentication) | AUTH-01 to AUTH-12 | 12 |
| [3. Account Overview and Account Management](#3-account-overview-and-account-management) | ACC-01 to ACC-08 | 8 |
| [4. Open New Account](#4-open-new-account) | OPEN-01 to OPEN-08 | 8 |
| [5. Funds Transfer](#5-funds-transfer) | TRF-01 to TRF-18 | 18 |
| [6. Bill Payment](#6-bill-payment) | PAY-01 to PAY-11 | 11 |
| [7. Transaction History and Search](#7-transaction-history-and-search) | TXN-01 to TXN-14 | 14 |
| [8. Loan Applications](#8-loan-applications) | LOAN-01 to LOAN-10 | 10 |
| [9. Customer Profile and Personal Information](#9-customer-profile-and-personal-information) | PRO-01 to PRO-12 | 12 |
| [10. Security and Access Control](#10-security-and-access-control) | SEC-01 to SEC-11 | 11 |
| [11. Usability, Accessibility and Compatibility](#11-usability-accessibility-and-compatibility) | UX-01 to UX-10 | 10 |
| [12. Reliability, Data Integrity and Non-Functional Testing](#12-reliability-data-integrity-and-non-functional-testing) | REL-01 to REL-18 | 18 |
| [13. Financial Invariants](#13-financial-invariants) | FI-01 to FI-10 | 10 |

Also: [execution template](#exploratory-testing-execution-template), [defect classification](#defect-classification), [exit criteria](#exit-criteria) and [final QA deliverables](#final-qa-deliverables).

## Before you start

| Rule | Why |
|---|---|
| Use made-up details only: name, address, phone and SSN | The site is public and shared |
| Use a password you use nowhere else | The same reason |
| Only perform security testing against the authorised demonstration environment, using customers you registered yourself | Other testers' records are not yours to open |
| Try injection patterns (SEC-08) and heavy traffic only on a copy of ParaBank on your own computer | The public site is shared, and belongs to someone else |
| Never open the **Admin Page** | It can clear the database and change settings for everyone |
| Write down every balance before you begin | You need it to prove that money moved correctly |

## How to read the grids

- **Priority:** **P1** is money or access to an account, **P2** is a key journey, **P3** is everything else.
- **Type:** the five testing categories used across Exploratest: Functional, Boundary, Navigation, Resilience and Security.
- **Run by:**
  - **Agent:** Exploratest runs it, using the approach named, and its checks can spot the problem.
  - **Agent + you:** the agent explores this area, but a person must judge the result or do the steps it cannot.
  - **You:** a person runs it by hand.

---

## 1. Customer Registration and Onboarding

**Objective:** Explore customer registration, validation and account creation.

**Risk areas:** Duplicate customer records; Incorrect customer data; Weak validation; Exposure of personal information; Registration failures.

| ID | Test case | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| REG-01 | Register a new customer using valid information | 1. Open Register. 2. Fill in every field with made-up details. 3. Select Register. | The customer is created once, a welcome message shows the username, and you are signed in. | P1 | Functional | You |
| REG-02 | Attempt registration with missing mandatory fields | 1. Submit the empty form. 2. Fill in everything, then clear one mandatory field at a time and submit. | Each missing field has its own message. No customer is created. | P2 | Boundary | You |
| REG-03 | Explore username uniqueness and duplicate registration | 1. Register a customer. 2. Register again with the same username. 3. Try the same username in capital letters. | The repeat is refused with a clear message, and the first customer is unchanged. | P1 | Boundary | You |
| REG-04 | Explore password complexity and confirmation | 1. Enter two different passwords. 2. Try a one-letter password. 3. Try a long password with symbols. | Different passwords are refused. Weak passwords are refused or warned about. The long one works at sign-in. | P1 | Security | You |
| REG-05 | Test invalid address and contact information | 1. Enter letters in Zip Code and Phone. 2. Enter only spaces in Address. 3. Submit. | Each invalid value is refused with a message beside its field. | P2 | Boundary | You |
| REG-06 | Explore special characters and unusually long inputs | 1. Register as Zoë O'Brien-Smith. 2. Register with a 500-letter first name. | Accents, apostrophes and hyphens are kept exactly. Too-long input is refused clearly, with no server error. | P2 | Boundary | You |
| REG-07 | Attempt registration with invalid SSN values | 1. Use made-up values only. 2. Try letters. 3. Try too few digits. 4. Try all zeros. | Each is refused with a clear message. The value is never repeated back in full. | P2 | Boundary | You |
| REG-08 | Investigate error messages and field-level validation | 1. Cause several errors at once. 2. Read each message. 3. Correct one field and submit again. | Each message names the field and how to fix it. What you typed is kept, except the passwords. | P2 | Navigation | You |

## 2. Login and Authentication

**Objective:** Validate customer authentication and session handling.

**Risk areas:** Unauthorised account access; Session management failures; Authentication bypass; Information disclosure.

**Charter:** Authentication and session management (High priority): Explore login, logout, invalid credentials, repeated failed attempts, session expiry and browser back navigation to discover authentication weaknesses, session persistence or unauthorised access.

| ID | Test case | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| AUTH-01 | Login with valid credentials | 1. Enter your username and password. 2. Select Log In. | The accounts overview opens for the right customer. | P1 | Functional | You |
| AUTH-02 | Login using an incorrect password | 1. Enter your username. 2. Enter a wrong password. 3. Select Log In. | Sign-in is refused. The message does not say which part was wrong. | P1 | Security | You |
| AUTH-03 | Login using an unknown username | 1. Enter a username that does not exist. 2. Enter any password. 3. Select Log In. | Sign-in is refused with the same message as a wrong password. | P1 | Security | You |
| AUTH-04 | Submit blank credentials | 1. Leave both fields empty and submit. 2. Leave only the password empty and submit. | A clear message asks for the missing details. Nobody is signed in. | P2 | Boundary | You |
| AUTH-05 | Explore case sensitivity | 1. Sign in with the password in the wrong case. 2. Sign in with the username in the wrong case. | The password must match exactly. Usernames are treated the same way as at registration. | P2 | Boundary | You |
| AUTH-06 | Test repeated failed login attempts | 1. Enter a wrong password five times for your own customer. 2. Sign in with the right password. | Repeated failures are slowed down, locked or reported. The right customer can still recover access. | P1 | Security | You |
| AUTH-07 | Explore session expiry | 1. Sign in. 2. Leave the page idle for 30 minutes. 3. Try a transfer. | The session has ended, you are told why, and no money moves. | P1 | Resilience | You |
| AUTH-08 | Use browser back and refresh after logout | 1. Open an account. 2. Log out. 3. Select Back, then refresh. | No account data can be loaded. You are asked to sign in. | P1 | Security | You |
| AUTH-09 | Attempt access to authenticated pages without logging in | 1. Copy the address of the accounts overview. 2. Log out. 3. Paste the address. | You are asked to sign in. No balances are shown. | P1 | Security | You |
| AUTH-10 | Log out and check the session has ended | 1. Sign in. 2. Select Log Out. 3. Type the address of the accounts overview. | The sign-in page opens. No balance or welcome name is shown until you sign in again. | P1 | Security | You |
| AUTH-11 | Sign in as a second customer after logging out | 1. Sign in as your first customer and open an account. 2. Log out. 3. Sign in as your second customer. 4. Select Back several times. | Only the second customer's details are ever shown. | P1 | Security | You |
| AUTH-12 | Open a signed-in address in another browser | 1. Sign in and open an account. 2. Copy the full address. 3. Paste it into a different browser. | You are asked to sign in. The address alone does not give access. | P1 | Security | You |

## 3. Account Overview and Account Management

**Objective:** Validate visibility and integrity of customer banking accounts.

**Risk areas:** Incorrect balances; Incorrect account ownership; Missing accounts; Data inconsistency.

| ID | Test case | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| ACC-01 | View account overview | 1. Open Accounts Overview. 2. Add up the balances yourself. | Every account is listed once, and the total equals the sum of the balances. | P1 | Security | Agent: *Account balance integrity* |
| ACC-02 | Open checking and savings accounts | 1. Open one checking account. 2. Open one savings account. 3. Open the details of each. | Each account opens and shows its own details. | P2 | Functional | Agent + you: *Opening a new account* |
| ACC-03 | Explore multiple accounts under one customer | 1. Hold at least three accounts. 2. Compare the overview with the accounts you opened. | All your accounts are listed, and none belongs to anyone else. | P1 | Security | You |
| ACC-04 | Verify account numbers and account types | 1. Note each number and type when you open it. 2. Open its details. | The number and type match everywhere they are shown. | P1 | Functional | You |
| ACC-05 | Explore account balance presentation | 1. Read every balance on the overview. 2. Check an account below zero, if you have one. | Every balance is an amount with two decimals. Negative amounts are easy to recognise. | P2 | Security | Agent: *Account balance integrity* |
| ACC-06 | Navigate between accounts | 1. Open one account. 2. Go back to the overview. 3. Open another. | The details always belong to the account you selected. | P2 | Navigation | Agent + you: *Landmark tour of the bank* |
| ACC-07 | Investigate accounts with zero balances | 1. Move all the money out of one account. 2. Look at the overview and its details. | The account stays listed with a balance of $0.00 and its history. | P2 | Boundary | You |
| ACC-08 | Explore account information after transactions | 1. Note the balances. 2. Make a transfer and a payment. 3. Open each account. | Each balance has changed by exactly the amount moved. | P1 | Functional | Agent + you: *Account balance integrity* |

## 4. Open New Account

**Objective:** Explore new account creation and associated business rules.

**Risk areas:** Duplicate accounts; Incorrect account types; Incorrect opening balances; Account creation failures.

| ID | Test case | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| OPEN-01 | Open a new checking account | 1. Open New Account. 2. Choose checking and a source account. 3. Submit. | A new number is shown, and the account is a checking account. | P1 | Functional | Agent + you: *Opening a new account* |
| OPEN-02 | Open a new savings account | 1. Open New Account. 2. Choose savings and a source account. 3. Submit. | A new number is shown, and the account is a savings account. | P1 | Functional | You |
| OPEN-03 | Explore opening an account from different source accounts | 1. Note the balances. 2. Open an account from each source in turn. 3. Compare the balances. | Only the chosen source falls, by exactly the opening deposit. | P1 | Functional | You |
| OPEN-04 | Attempt account creation with no eligible source account | 1. Leave less than the minimum deposit in every account. 2. Try to open an account. | It is refused with a clear reason. No account is created. | P1 | Boundary | You |
| OPEN-05 | Submit repeated requests | 1. Double-click Open New Account. 2. Check the overview. | One account is opened and one deposit is taken. | P1 | Resilience | You |
| OPEN-06 | Explore account creation during page refresh | 1. Submit the request. 2. Refresh at once. 3. Check the overview. | Either one account exists or none does. The deposit agrees with that. | P1 | Resilience | You |
| OPEN-07 | Verify newly created account appears in the overview | 1. Open an account and note its number. 2. Open Accounts Overview. | The new account is listed with the right balance, and the total is unchanged. | P1 | Functional | Agent + you: *Account balance integrity* |
| OPEN-08 | Investigate account numbering and duplicate records | 1. Open three accounts. 2. Compare their numbers. | Every number is different, and each account is listed once. | P2 | Security | You |

## 5. Funds Transfer

**Objective:** Explore the accuracy and integrity of internal money transfers.

**Risk areas:** Incorrect financial calculations; Duplicate transactions; Funds disappearing; Unauthorised overdrafts; Inconsistent account balances.

**Charter:** Financial rounding and decimal precision: Explore transfers and payments using fractional amounts, multiple decimal places and very small values to discover rounding errors, unexpected precision or incorrect account balances.

**Charter:** Available balance versus account balance: Explore transactions that approach or exceed the available balance to discover incorrect balance calculations, unexpected overdrafts or inconsistent validation.

**Charter:** Financial transaction limits: Explore repeated transactions, unusually large values and different transaction combinations to discover missing limits, inconsistent validation or unexpected processing.

| ID | Test case | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| TRF-01 | Transfer funds between checking and savings | 1. Note both balances. 2. Transfer $10.00 from checking to savings. 3. Transfer it back. | Each transfer moves exactly $10.00. Both accounts end where they began. | P1 | Functional | You |
| TRF-02 | Transfer funds between two checking accounts | 1. Note both balances. 2. Transfer $10.00. | One falls by $10.00 and the other rises by $10.00. | P1 | Functional | You |
| TRF-03 | Transfer funds between two savings accounts | 1. Note both balances. 2. Transfer $10.00. | One falls by $10.00 and the other rises by $10.00. | P1 | Functional | You |
| TRF-04 | Attempt transfer of the full available balance | 1. Transfer the exact available amount. | The transfer succeeds and leaves $0.00 available. | P1 | Boundary | You |
| TRF-05 | Attempt transfer exceeding available funds | 1. Transfer one cent more than the available amount. 2. Try 999999999. | It is refused, or an agreed overdraft is explained first. | P1 | Boundary | Agent + you: *Money transfer boundaries* |
| TRF-06 | Attempt zero-value transfer | 1. Enter 0 and submit. 2. Enter 0.00 and submit. | It is refused with a clear message. No transaction is recorded. | P1 | Boundary | Agent: *Money transfer boundaries* |
| TRF-07 | Attempt negative-value transfer | 1. Enter -1 and submit. 2. Enter -0.01 and submit. | It is refused with a clear message. No money moves in either direction. | P1 | Boundary | Agent: *Money transfer boundaries* |
| TRF-08 | Enter alphabetic and special characters | 1. Try letters. 2. Try $10. 3. Try 1,000. 4. Leave the amount empty. | Each is accepted correctly or refused clearly. There is never a server error. | P2 | Boundary | Agent + you: *Money transfer boundaries* |
| TRF-09 | Submit repeated transfers | 1. Double-click Transfer. 2. Go back and submit again. 3. Check the history. | Money moves once for each transfer the customer means to make. | P1 | Resilience | Agent + you: *Repeated payments* |
| TRF-10 | Refresh or navigate away during submission | 1. Submit a transfer and refresh at once. 2. Submit another and open a different page. 3. Check both balances. | Each transfer happened fully or not at all, and never twice. | P1 | Resilience | You |
| TRF-11 | Verify source and destination balances | 1. Note both balances. 2. Transfer $25.50. 3. Compare both accounts and the total. | The fall equals the rise, to the cent. The total is unchanged. | P1 | Functional | Agent + you: *Account balance integrity* |
| TRF-12 | Verify transaction history | 1. Make a transfer. 2. Open the history of both accounts. | It appears once in each: a debit in one and a credit in the other, with the same amount and date. | P1 | Functional | You |
| TRF-13 | Transfer amounts with three or more decimal places | 1. Transfer 10.005. 2. Transfer 0.001. 3. Compare both balances and both histories. | The amount is refused, or rounded to the same whole cents in both accounts and both histories. | P1 | Boundary | Agent: *Financial rounding and decimal precision* |
| TRF-14 | Make many one-cent transfers | 1. Note both balances. 2. Transfer 0.01 ten times. 3. Compare the balances. | The balances move by exactly $0.10. No cent is lost or created. | P1 | Boundary | Agent + you: *Financial rounding and decimal precision* |
| TRF-15 | Transfer the balance and one cent either side of it | 1. Transfer the balance less 0.01. 2. Put it back. 3. Transfer exactly the balance. 4. Put it back. 5. Transfer the balance plus 0.01. | The first two are accepted. The last is refused, unless an overdraft was agreed. | P1 | Boundary | Agent + you: *Available balance versus account balance* |
| TRF-16 | Spend the same money twice | 1. Transfer most of the balance. 2. At once, pay a bill for the same amount from the same account. | The second is refused: the available balance already allows for the first. | P1 | Boundary | Agent + you: *Available balance versus account balance* |
| TRF-17 | Transfer and pay an unusually large amount | 1. Transfer 1000000. 2. Pay a bill of 999999999. 3. Compare the messages. | Both are refused with the same clear reason. No balance changes. | P1 | Boundary | Agent: *Financial transaction limits* |
| TRF-18 | Go past a limit with several smaller transactions | 1. Find the largest amount accepted. 2. Send it several times in a row, by transfer and by bill payment. | Any limit covers the total, not only each transaction, and is explained. | P2 | Boundary | Agent + you: *Financial transaction limits* |

## 6. Bill Payment

**Objective:** Explore payment processing, beneficiary information and transaction integrity.

**Risk areas:** Incorrect beneficiary; Duplicate payments; Incorrect payment amounts; Incorrect account debits; Missing payment records.

| ID | Test case | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| PAY-01 | Pay an existing payee | 1. Pay someone you have already paid. 2. Compare both payments in the history. | The payment goes to the same payee, and is recorded separately from the first. | P1 | Functional | You |
| PAY-02 | Add a new payee | 1. Enter a made-up payee's name, address, phone and account number. 2. Pay $5.00. | The confirmation shows the new payee exactly as you typed it. | P1 | Functional | You |
| PAY-03 | Submit payment using valid information | 1. Fill in every field. 2. Pay $20.00. | The payment is accepted once, and the confirmation names the payee, amount and account. | P1 | Functional | You |
| PAY-04 | Attempt payment with missing beneficiary details | 1. Clear each field in turn and submit. | Each has its own message, and what you typed elsewhere is kept. No money moves. | P2 | Boundary | Agent + you: *Bill payment inputs* |
| PAY-05 | Explore invalid account numbers | 1. Enter different numbers in Account and Verify Account. 2. Try letters. 3. Try a very long number. | Each is refused with a message beside the field. No money moves. | P1 | Boundary | Agent + you: *Bill payment inputs* |
| PAY-06 | Explore different payment amounts | 1. Pay $0.01. 2. Pay $19.99. 3. Try 10.999. | Valid amounts are taken to the cent. More than two decimals is refused or rounded the same everywhere. | P1 | Boundary | Agent + you: *Bill payment inputs* |
| PAY-07 | Attempt zero and negative payments | 1. Try 0. 2. Try -20. | Both are refused, and no money moves in either direction. | P1 | Boundary | Agent: *Bill payment inputs* |
| PAY-08 | Explore payment exceeding available funds | 1. Pay one cent more than the available amount. | It is refused with a clear reason. The balance is unchanged. | P1 | Boundary | You |
| PAY-09 | Submit repeated payments | 1. Double-click Send Payment. 2. Go back and send it again. 3. Check the history. | One click takes one payment. A repeat is clearly a new payment. | P1 | Resilience | Agent + you: *Repeated payments* |
| PAY-10 | Verify payment confirmation | 1. Pay a bill. 2. Compare the confirmation with what you entered. | The payee, amount and source account all match. | P1 | Functional | You |
| PAY-11 | Verify account balance and transaction history | 1. Note the balance. 2. Pay a bill. 3. Open the account. | The balance falls by the amount paid, and one matching debit is recorded. | P1 | Functional | Agent + you: *Account balance integrity* |

## 7. Transaction History and Search

**Objective:** Validate transaction visibility, accuracy and filtering.

**Risk areas:** Missing transactions; Incorrect transaction amounts; Incorrect debit/credit classification; Inconsistent financial records.

**Charter:** Transaction ordering and date integrity: Explore transactions created in quick succession, different dates and unusual date inputs to discover incorrect transaction ordering, missing records or inconsistent timestamps.

**Charter:** Multiple transaction reconciliation: Explore combinations of deposits, transfers, bill payments and withdrawals to discover discrepancies between individual transactions, transaction history and account totals.

| ID | Test case | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| TXN-01 | View account transaction history | 1. Open an account. 2. Read its activity list. | Every transaction you made is listed once, with its date, description and amount. | P1 | Functional | You |
| TXN-02 | Search using a valid transaction date | 1. Open Find Transactions. 2. Search for a date on which you moved money. | Exactly the transactions from that date are listed. | P2 | Functional | You |
| TXN-03 | Search using invalid date values | 1. Try 02-30-2026. 2. Try letters. 3. Leave it empty. 4. Put a range's end before its start. | Each gets a clear message. There is never a server error. | P2 | Boundary | Agent + you: *Transaction search* |
| TXN-04 | Explore transactions across multiple accounts | 1. Search in one account. 2. Repeat the search in another. | Each search lists only the chosen account's transactions. | P2 | Functional | You |
| TXN-05 | Verify debit and credit entries | 1. Transfer money between two accounts. 2. Open the history of each. | Money out is a debit and money in is a credit, never the other way round. | P1 | Functional | You |
| TXN-06 | Verify transaction amounts | 1. Search for an amount you moved. 2. Compare it with your notes. | The right transactions are found, with amounts correct to the cent. | P1 | Functional | Agent + you: *Transaction search* |
| TXN-07 | Explore transactions immediately after transfers | 1. Make a transfer. 2. Open the history straight away. | The transfer is already listed, and the balance includes it. | P1 | Functional | You |
| TXN-08 | Explore empty transaction histories | 1. Filter by a month with no activity. 2. Search for an amount never used. | The page says that nothing was found. It is not blank or an error. | P3 | Boundary | Agent + you: *Transaction search* |
| TXN-09 | Investigate sorting and ordering | 1. Make three transactions. 2. Look at their order. | The order is consistent and easy to follow, also within the same day. | P3 | Navigation | You |
| TXN-10 | Compare transaction history against account balances | 1. Start from the opening balance. 2. Add the credits and take off the debits. | The result equals the balance shown. | P1 | Security | You |
| TXN-11 | Make several transactions in quick succession | 1. Make five transfers of different amounts, one straight after another. 2. Open both histories. | All five are listed once, in the order they were made, with matching dates in both accounts. | P1 | Functional | Agent + you: *Transaction ordering and date integrity* |
| TXN-12 | Search with unusual dates | 1. Search 02-30-2026. 2. Search a future date. 3. Search a range that ends before it starts. | Each impossible date is refused with a clear message. A future date finds nothing. No server error. | P2 | Functional | Agent + you: *Transaction ordering and date integrity* |
| TXN-13 | Reconcile a mixture of transactions | 1. Note the opening balances. 2. Make a transfer, a bill payment and a new account. 3. Work out each balance from its history. | Each balance equals its opening balance, plus credits and minus debits. | P1 | Security | Agent: *Multiple transaction reconciliation* |
| TXN-14 | Compare the total with the accounts after many transactions | 1. Make ten transactions across every account. 2. Compare the overview total with the sum of the accounts. | The total equals the sum of the accounts. Transfers between your own accounts never change it. | P1 | Security | Agent: *Multiple transaction reconciliation* |

## 8. Loan Applications

**Objective:** Explore loan application submission and decision processing.

**Risk areas:** Incorrect eligibility decisions; Incorrect loan calculations; Invalid application acceptance; Duplicate applications.

| ID | Test case | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| LOAN-01 | Submit an application using valid information | 1. Ask for $100 with $20 down. 2. Choose the source account. 3. Submit. | A clear decision is given, with the lender and the date. | P1 | Functional | You |
| LOAN-02 | Explore different loan amounts | 1. Ask for $1. 2. Ask for $1,000. 3. Ask for 999999999. | Each gets a sensible decision. There is never a server error. | P2 | Boundary | Agent + you: *Loan request limits* |
| LOAN-03 | Explore different down-payment values | 1. Ask for $100 with 0 down. 2. Repeat with $10. 3. Repeat with $100. | Decisions are consistent. A larger down payment never makes approval harder. | P2 | Boundary | Agent + you: *Loan request limits* |
| LOAN-04 | Attempt zero or negative loan amounts | 1. Ask for 0. 2. Ask for -100. | Both are refused with a clear message. No loan account is created. | P1 | Boundary | Agent + you: *Loan request limits* |
| LOAN-05 | Explore down payments exceeding loan amounts | 1. Ask for $100 with $200 down. | It is refused with the reason, and no money is taken. | P1 | Boundary | You |
| LOAN-06 | Investigate insufficient account balances | 1. Choose an account that holds less than the down payment. 2. Submit. | It is refused with the reason, and the balance is unchanged. | P1 | Boundary | You |
| LOAN-07 | Explore loan eligibility responses | 1. Cause an approval. 2. Cause a refusal. 3. Repeat each with the same values. | The same values always get the same decision. | P2 | Functional | You |
| LOAN-08 | Submit repeated applications | 1. Double-click Apply Now. 2. Check the overview. | One application gives one decision, one loan account and one down payment. | P1 | Resilience | You |
| LOAN-09 | Verify loan approval or rejection messages | 1. Read each decision as a customer would. | It says what was decided and why, in plain words. | P2 | Navigation | You |
| LOAN-10 | Investigate loan application status | 1. Get a loan approved. 2. Look for it on the overview. 3. Open its details. | The loan account is listed with the right amount, and the down payment was taken once. | P1 | Functional | You |

## 9. Customer Profile and Personal Information

**Objective:** Validate customer profile maintenance and data integrity.

**Risk areas:** Incorrect customer records; Data loss; Unauthorised profile changes; Personal data exposure.

**Charter:** Customer profile and data persistence: Explore updating customer details, navigating away, refreshing and logging back in to discover missing updates, incorrect customer information or data that fails to persist.

| ID | Test case | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| PRO-01 | View customer profile | 1. Open Update Contact Info. 2. Compare it with what you registered. | Your own details are shown, and they match. | P2 | Functional | You |
| PRO-02 | Update address | 1. Change the street, city, state and zip code. 2. Save. 3. Open the page again. | The new address is saved, and nothing else has changed. | P2 | Functional | You |
| PRO-03 | Update telephone number | 1. Change the phone number. 2. Save. 3. Open the page again. | The new number is saved, and nothing else has changed. | P2 | Functional | You |
| PRO-04 | Change personal information | 1. Change the first and last name. 2. Save. 3. Look at the welcome message. | The new name is saved and shown everywhere. | P2 | Functional | You |
| PRO-05 | Submit invalid contact information | 1. Enter letters in Phone and Zip Code. 2. Save. | Each is refused with a message, and the old details are kept. | P2 | Boundary | You |
| PRO-06 | Explore blank mandatory fields | 1. Clear each mandatory field in turn. 2. Save. | Each is refused with its own message, and the old details are kept. | P2 | Boundary | You |
| PRO-07 | Explore special characters | 1. Save the name Zoë O'Brien-Smith. 2. Open the page again. | The name is kept and shown exactly as typed. | P2 | Boundary | You |
| PRO-08 | Refresh after updating information | 1. Save a change. 2. Refresh the page. | The change is still there, and it is not sent twice. | P2 | Resilience | You |
| PRO-09 | Logout and log back in to verify persistence | 1. Save a change. 2. Log out. 3. Sign in and open the page. | The change is still there. | P2 | Functional | You |
| PRO-10 | Navigate away without saving | 1. Change the phone number, but do not save. 2. Open Accounts Overview. 3. Open Update Contact Info again. | The old number is shown. Nothing was saved without you choosing to. | P2 | Functional | You |
| PRO-11 | Navigate away after saving | 1. Save a new address. 2. Visit three other pages. 3. Open Update Contact Info again. | The new address is shown in full, and nothing else has changed. | P2 | Functional | You |
| PRO-12 | Check several changes from another browser | 1. Change the name, address and phone together and save. 2. Log out. 3. Sign in with a different browser. | Every change is there, and the welcome message shows the new name. | P2 | Functional | You |

## 10. Security and Access Control

**Objective:** Explore security weaknesses and unauthorised access scenarios.

**Risk areas:** Broken access control; Customer data exposure; Session vulnerabilities; Injection vulnerabilities; Unauthorised transactions.

**Charter:** Account access and ownership (High priority): Explore accessing different account numbers and customer records through navigation and URL changes to discover whether customers can access accounts or information belonging to other customers.

| ID | Test case | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| SEC-01 | Attempt access to another customer's account | 1. Register two customers of your own. 2. Note an account number of the second. 3. Sign in as the first and try to open it. | Access is refused, and nothing about the account is shown. | P1 | Security | You |
| SEC-02 | Modify account identifiers in URLs | 1. Open an account of your first customer. 2. Change the id in the address to your second customer's account. | Access is refused. An id that does not exist gets the same answer. | P1 | Security | You |
| SEC-03 | Attempt unauthenticated access to banking functions | 1. Log out. 2. Open the transfer, bill payment and loan pages by address. | You are asked to sign in each time. No form can be used. | P1 | Security | You |
| SEC-04 | Test session behaviour after logout | 1. Open two tabs. 2. Log out in one. 3. Try a transfer in the other. | It is refused, and no money moves. | P1 | Security | You |
| SEC-05 | Explore direct navigation to protected pages | 1. Bookmark a signed-in page. 2. Close the browser. 3. Open the bookmark. | You are asked to sign in. No customer data appears first. | P1 | Security | You |
| SEC-06 | Investigate password handling | 1. Watch the password field as you type. 2. Look for the password in the address bar and page source after signing in. | The password is hidden, sent only over https and never shown again. | P1 | Security | You |
| SEC-07 | Explore sensitive information displayed in pages | 1. Visit every page. 2. Look for your SSN, password and full personal details. | Only what the page needs is shown, and the SSN is never shown in full. | P1 | Security | You |
| SEC-08 | Test input handling against common injection patterns | 1. Run ParaBank on your own computer. 2. Try a quote mark and a script tag in each form there. 3. Read the results. | Input is shown as plain text or refused. No script runs and no database error is shown. | P1 | Security | You |
| SEC-09 | Investigate browser session persistence | 1. Sign in. 2. Close the browser and open it again. 3. Open the accounts page. | You are asked to sign in, unless you chose to stay signed in. | P2 | Security | You |
| SEC-10 | Open another customer's transaction by its address | 1. Note the address of a transaction of your second customer. 2. Sign in as your first customer. 3. Paste the address. | Access is refused, and nothing about the transaction is shown. | P1 | Security | You |
| SEC-11 | Check that every account list holds only your own accounts | 1. Sign in as your first customer. 2. Open the account lists on the transfer, bill payment, loan and find transactions pages. | Only your first customer's accounts are listed. Your second customer's never appear. | P1 | Security | You |

## 11. Usability, Accessibility and Compatibility

**Objective:** Explore the overall customer experience.

**Risk areas:** Poor customer experience; Inaccessible banking journeys; Navigation failures; Inconsistent presentation.

| ID | Test case | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| UX-01 | Navigate using menus and links | 1. Follow every menu, header and footer link except Admin Page. | Each opens the page its name promises. | P2 | Navigation | Agent + you: *Landmark tour of the bank* |
| UX-02 | Explore browser back and forward navigation | 1. Open three pages. 2. Go back twice, then forward twice. | The right page shows each time, and no form is sent again. | P2 | Navigation | You |
| UX-03 | Test page refresh behaviour | 1. Refresh each main page. 2. Refresh a confirmation page. | The page reloads the same, and no transaction is repeated. | P2 | Resilience | You |
| UX-04 | Explore form error messages | 1. Submit each form with a mistake. 2. Read the messages. | Each message is beside its field and says how to fix it. | P2 | Navigation | Agent + you: *Bill payment inputs* |
| UX-05 | Test keyboard navigation | 1. Put the mouse away. 2. Sign in, transfer $1.00 and log out. | Every control can be reached and used, and you can always see where you are. | P1 | Navigation | You |
| UX-06 | Explore tab order | 1. Press Tab through each form. | The order follows the page, and nothing is skipped or trapped. | P2 | Navigation | You |
| UX-07 | Test screen resizing | 1. Use a phone-sized window. 2. Zoom to 200%. | Nothing is cut off or overlaps, and tables can still be read. | P2 | Navigation | You |
| UX-08 | Explore different browsers | 1. Repeat a transfer and a payment in Chrome, Edge and Firefox. | The pages look and work the same. | P3 | Navigation | You |
| UX-09 | Investigate broken links and images | 1. Visit every page. 2. Look for missing images and links that fail. | Every link and image loads. | P2 | Navigation | Agent + you: *Landmark tour of the bank* |
| UX-10 | Explore inconsistent page layouts | 1. Compare headings, menus, buttons and spacing across the pages. 2. Run an accessibility scan on each. | The pages share one layout and wording, and the scan finds no WCAG 2.2 AA problems. | P3 | Navigation | Agent + you: *Bank accessibility sweep* |

## 12. Reliability, Data Integrity and Non-Functional Testing

**Objective:** Assess application resilience and consistency.

**Risk areas:** Data corruption; Transaction duplication; Application instability; Performance degradation; Inconsistent financial information.

**Charter:** Concurrent financial transactions (High priority): Explore performing transfers and payments from multiple browser tabs or sessions simultaneously to discover race conditions, incorrect balances, duplicate transactions or inconsistent account records.

**Charter:** Transaction failure and recovery (Medium priority): Explore interrupting transactions through page refreshes, browser navigation, timeouts and unexpected server responses to discover whether transactions are partially processed, duplicated or left in inconsistent states.

**Charter:** Transaction atomicity: Explore interrupted transfers and payments to discover situations where one side of a transaction succeeds but the corresponding side fails.

| ID | Test case | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| REL-01 | Refresh pages during transactions | 1. Submit a transfer, a payment and a loan request. 2. Refresh straight after each. | Each happened once or not at all, and the balances agree. | P1 | Resilience | You |
| REL-02 | Explore repeated submission behaviour | 1. Send the same transfer several times quickly. 2. Check the history. | Each deliberate request is recorded once, and the balances agree. | P1 | Resilience | Agent + you: *Repeated payments* |
| REL-03 | Investigate browser timeout behaviour | 1. Slow the connection in the browser's developer tools. 2. Pay a bill. 3. Go offline before it finishes. | You are told what happened, and the balances agree with the message. | P1 | Resilience | You |
| REL-04 | Explore concurrent sessions | 1. Sign in as the same customer in two browsers. 2. Transfer in one. 3. Refresh the other. | Both show the same balances after the refresh. | P2 | Resilience | You |
| REL-05 | Open multiple browser tabs | 1. Open different accounts in several tabs. 2. Act in one, then another. | Each action applies to the account shown in its own tab. | P2 | Resilience | You |
| REL-06 | Explore simultaneous account operations | 1. In two tabs, prepare transfers that each need more than half the balance. 2. Submit both. | The second is refused if there is not enough money left. | P1 | Resilience | You |
| REL-07 | Investigate application response times | 1. Time each main page three times by hand. 2. Note the slowest. | Pages respond within 3 seconds on a normal connection. Slower pages are recorded. | P3 | Resilience | You |
| REL-08 | Explore large transaction histories | 1. Open the account with the most transactions. 2. Filter and scroll through it. | The list stays quick to use, and is complete. | P3 | Resilience | You |
| REL-09 | Investigate unexpected server responses | 1. Use every form with valid and unusual values. 2. Note any error page. | There are no server errors, and no page shows technical details. | P1 | Resilience | Agent + you: *Bill payment inputs* |
| REL-10 | Compare account balances across different screens | 1. Compare the overview, the account details and the form lists. | The same account shows the same balance everywhere. | P1 | Security | Agent + you: *Account balance integrity* |
| REL-11 | Transfer and pay a bill at the same time | 1. Note the balances. 2. Prepare a transfer in one tab and a payment from the same account in another. 3. Submit both at once. | Both are recorded once, and the balance falls by exactly the two amounts together. | P1 | Resilience | You |
| REL-12 | Send the same payment from two tabs | 1. Fill in the same payment in two tabs. 2. Submit both at once. 3. Check the history. | Each payment recorded has its own confirmation, and the balance matches the history. | P1 | Resilience | You |
| REL-13 | Move money in both directions from two browsers | 1. Sign in as the same customer in two browsers. 2. Prepare opposite transfers between the same two accounts. 3. Submit both at once. | Each is recorded once in both accounts, and the total of all accounts is unchanged. | P1 | Resilience | You |
| REL-14 | Go back during a payment | 1. Select Send Payment and press Back at once. 2. Select Forward. 3. Check the balance and history. | The payment happened fully or not at all, and never twice. | P2 | Resilience | You |
| REL-15 | Retry a transfer after losing the connection | 1. Select Transfer and go offline at once in the browser's developer tools. 2. Go back online and check the history. 3. Send the transfer again only if it is missing. | The history shows clearly whether the first transfer happened, so money moves only once. | P2 | Resilience | You |
| REL-16 | Refresh while opening an account | 1. Note the balances. 2. Select Open New Account and refresh at once. 3. Open Accounts Overview. | One account was opened with its full opening deposit, or none was and no money moved. | P2 | Resilience | You |
| REL-17 | Close the tab during a transfer | 1. Note both balances. 2. Select Transfer and close the tab at once. 3. Sign in again and compare both accounts. | The transfer happened in both accounts or in neither, and both histories agree. | P1 | Resilience | You |
| REL-18 | Lose the connection during a payment | 1. Note the balance. 2. Select Send Payment and go offline at once. 3. Reconnect and compare the balance with the history. | The money left and is in the history, or neither happened. The payment is never half done. | P1 | Resilience | You |

## 13. Financial Invariants

**Objective:** Prove the rules about money that must remain true regardless of the transactions performed.

**Risk areas:** Money lost or created; Duplicate payments; Missing records; Wrong accounts; Rounding errors.

The agent checks all ten after **every** step of every approach that moves money, by comparing the bank's own balances and histories before and after. The approach named is the best one for provoking each problem.

| ID | Test case | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| FI-01 | Source debit equals destination credit | 1. Note both balances. 2. Transfer 25.50 between two accounts. 3. Compare them. | One falls and the other rises by exactly 25.50. **Look for:** Money discrepancies during transfers. | P1 | Security | Agent: *Money transfer boundaries* |
| FI-02 | Failed transactions do not change balances | 1. Note the balances. 2. Send a transfer that is refused. 3. Compare the balances and histories. | No balance or history changes. **Look for:** Unintended financial deductions. | P1 | Security | Agent: *Money transfer boundaries* |
| FI-03 | Successful transactions appear in history | 1. Make a transfer. 2. Open the history of both accounts. | A debit is in one and a credit in the other, for the right amount. **Look for:** Missing transaction records. | P1 | Security | Agent: *Money transfer boundaries* |
| FI-04 | Account balance reconciles with transactions | 1. Note the opening balance. 2. Make several transactions. 3. Add the credits and take away the debits. | The result is the balance shown. **Look for:** Incorrect running balances. | P1 | Security | Agent: *Multiple transaction reconciliation* |
| FI-05 | Repeated submissions do not duplicate payments | 1. Double-click Send Payment. 2. Go back and refresh. 3. Compare the balance and history. | The payment is made once. **Look for:** Duplicate financial processing. | P1 | Security | Agent: *Repeated payments* |
| FI-06 | Zero-value transactions do not move money | 1. Transfer 0. 2. Transfer 0.00. 3. Compare the balances and histories. | No money moves and nothing is recorded. **Look for:** Invalid transaction processing. | P2 | Security | Agent: *Money transfer boundaries* |
| FI-07 | Negative amounts are rejected where inappropriate | 1. Transfer -1. 2. Pay a bill of -1. 3. Compare the balances. | Both are refused, and no money moves the wrong way. **Look for:** Incorrect debit/credit handling. | P1 | Security | Agent: *Money transfer boundaries* |
| FI-08 | Account balances remain consistent across pages | 1. Make a transfer. 2. Compare the balance on the overview, the account details and a refreshed page. | Every page shows the same balance. **Look for:** Stale or inconsistent information. | P1 | Security | Agent: *Account balance integrity* |
| FI-09 | Transactions affect the correct accounts | 1. Note the balance of every account. 2. Transfer between two of them. 3. Compare them all. | Only the two named accounts change. **Look for:** Incorrect account allocation. | P1 | Security | Agent: *Money transfer boundaries* |
| FI-10 | Currency amounts retain their precision | 1. Transfer 10.10, 33.33 and 0.01. 2. Transfer 10.005. 3. Compare the balances and histories. | Amounts stay exact to the cent, and any rounding is the same everywhere. **Look for:** Rounding and decimal errors. | P1 | Security | Agent: *Financial rounding and decimal precision* |

---

## Exploratory Testing Execution Template

For each charter, capture:

| Field | Description |
|---|---|
| Charter ID | Unique identifier |
| Section | Functional testing area |
| Objective | What is being explored |
| Test data | Input values and account details |
| Actions | Steps performed |
| Observations | Actual application behaviour |
| Expected behaviour | Intended outcome |
| Result | Pass / Fail / Observation |
| Defect reference | Jira or defect ID |
| Severity | Critical / High / Medium / Low |
| Evidence | Screenshot, logs or recording |
| Risk | Business and customer impact |

## Coverage by Testing Category

| Testing category | Charters | Approaches the agent runs | Tests |
|---|---|---|---:|
| Functional exploration | Customer profile and data persistence; Transaction ordering and date integrity | Opening a new account; Transaction search; Transaction ordering and date integrity | 38 |
| Boundary and negative testing | Financial rounding and decimal precision; Available balance versus account balance; Financial transaction limits | Money transfer boundaries; Bill payment inputs; Loan request limits; Financial rounding and decimal precision; Available balance versus account balance; Financial transaction limits | 35 |
| Navigation and usability | Covered by the agent's approaches | Landmark tour of the bank; Bank accessibility sweep | 13 |
| Resilience and integration | Concurrent financial transactions; Transaction failure and recovery; Transaction atomicity | Repeated payments | 26 |
| Security and data integrity | Authentication and session management; Account access and ownership; Multiple transaction reconciliation | Account balance integrity; Multiple transaction reconciliation | 38 |

## Defect Classification

| Severity | Meaning |
|---|---|
| Critical | Financial loss, unauthorised access or major financial data corruption |
| High | Incorrect transaction processing or significant banking functionality failure |
| Medium | Functional issue with a workaround |
| Low | Cosmetic or minor usability issue |

## Exit Criteria

1. All critical banking workflows explored.
2. High-risk financial transactions assessed.
3. Account balance and transaction integrity investigated.
4. Authentication and access control explored.
5. Defects documented with reproducible evidence.
6. Outstanding risks and testing limitations reported.

## Final QA Deliverables

- Exploratory testing charter pack.
- Session-based testing records.
- Defect reports.
- Screenshots and supporting evidence.
- Risk assessment.
- Test execution summary.
- Recommendations for further testing.

---

## Running the agent's part

1. Put `PARABANK_USERNAME` and `PARABANK_PASSWORD` in the `.env` file and restart the web app.
2. On the **New run** page choose **ParaBank demo bank**, tick the tests to run and select **Start run**. They are listed by testing category, then by the sections above.
3. Read the results in **Reports**, then do the tests marked *You* and *Agent + you* by hand.

**What the agent cannot do yet:** register, sign out or change the profile (these pages are blocked, to protect its own sign-in), close the browser or lose the connection part-way through a payment, act as a second customer, go offline, or use a phone-sized screen.

**For the money checks to mean the most:** give the customer at least two accounts, or transfers can only go from an account to itself. Leave that customer alone while a run is in progress: money you move by hand looks like money that moved by itself.
