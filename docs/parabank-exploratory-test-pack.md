# Exploratory test pack: financial services (ParaBank)

An exploratory test pack for a retail banking site, written for [ParaBank](https://parabank.parasoft.com/parabank/index.htm), Parasoft's public practice bank. The sections and risks apply to most online banks.

[← Back to the README](../README.md)

## Contents

| Section | Main risk | Tests |
|---|---|---:|
| [1. Sign-in and sessions](#1-sign-in-and-sessions) | Someone else gets into an account | 6 |
| [2. Accounts and balances](#2-accounts-and-balances) | Customers see the wrong money | 6 |
| [3. Opening accounts](#3-opening-accounts) | Money is created, lost or misplaced | 4 |
| [4. Money transfers](#4-money-transfers) | Money moves wrongly, or twice | 8 |
| [5. Bill payments](#5-bill-payments) | Money goes to the wrong payee | 7 |
| [6. Loans](#6-loans) | Lending that should be refused | 5 |
| [7. Transaction history and search](#7-transaction-history-and-search) | The record does not match what happened | 6 |
| [8. Customer details and privacy](#8-customer-details-and-privacy) | Personal data is exposed or damaged | 5 |
| [9. Navigation, accessibility and mobile](#9-navigation-accessibility-and-mobile) | Customers cannot use the bank | 6 |
| [10. Resilience and errors](#10-resilience-and-errors) | Failures leave money in doubt | 5 |

**58 tests.** Expected results describe how a bank should behave. ParaBank is a practice site and may not meet them all: each difference is a finding to record.

## Before you start

| Rule | Why |
|---|---|
| Use made-up details only: name, address, phone and social security number | The site is public and shared |
| Use a password you use nowhere else | The same reason |
| Never open the **Admin Page** | It can clear the database and change settings for everyone |
| Do not send attack strings (SQL injection, scripts) or heavy traffic to the public site | It belongs to someone else. Use a copy running on your own computer |
| Look only at your own accounts | Other testers' records are not yours to open |
| Write down every balance before you begin | You need it to prove that money moved correctly |
| Expect your customer to disappear at times | The shared database can be reset. Register again and note it in the session |

## How to read the grids

- **Priority:** **P1** is money or access to an account, **P2** is a key journey, **P3** is everything else.
- **Type:** the five testing categories used across Exploratest: Functional, Boundary, Navigation, Resilience and Security.
- **Run by:**
  - **Agent:** Exploratest runs it, using the approach named, and its checks can spot the problem.
  - **Agent + you:** the agent explores this area, but a person must judge the result or do the steps it cannot.
  - **You:** a person runs it.

---

## 1. Sign-in and sessions

**Mission:** explore signing in and out with wrong, missing and repeated details, to discover ways into an account that should be closed.

| ID | Test | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| AUTH-01 | Valid sign-in | 1. Enter your username and password. 2. Select Log In. | The accounts overview opens and shows your name. | P1 | Functional | You |
| AUTH-02 | Wrong details | 1. Right username, wrong password. 2. Wrong username, right password. | Both are refused with the same message, so it does not reveal which one was wrong. | P1 | Security | You |
| AUTH-03 | Missing or altered details | 1. Leave each field empty in turn. 2. Add spaces before and after. 3. Change the capital letters. | Empty fields get a clear message. The password must match exactly. | P2 | Boundary | You |
| AUTH-04 | Sign out, then go back | 1. Sign in and open an account. 2. Log out. 3. Use the browser's Back button, then refresh. | No account data can be loaded. You are asked to sign in. | P1 | Security | You |
| AUTH-05 | Open a page without signing in | 1. Copy the address of the accounts page. 2. Log out. 3. Paste the address. | You are asked to sign in. No balances are shown. | P1 | Security | You |
| AUTH-06 | Idle session | 1. Sign in. 2. Leave the page idle for 30 minutes. 3. Try a transfer. | The session has ended, you are told why, and no money moves. | P2 | Resilience | You |

## 2. Accounts and balances

**Mission:** explore balances and totals before and after money moves, to discover figures that do not add up.

| ID | Test | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| ACC-01 | The total adds up | 1. Open Accounts Overview. 2. Add up the balances yourself. | The total equals the sum of the accounts. | P1 | Security | Agent: *Account balance integrity* |
| ACC-02 | Balances are amounts | 1. Open the overview after several transfers. 2. Read every balance. | Every balance is money with two decimals. None is blank or shows an error such as NaN. | P1 | Security | Agent: *Account balance integrity* |
| ACC-03 | Overview matches the account | 1. Note a balance on the overview. 2. Open that account. | The account number, balance and available amount agree. | P1 | Functional | You |
| ACC-04 | Balance matches the history | 1. Open an account. 2. Start from its opening balance, add the credits and take off the debits. | The result equals the balance shown. | P1 | Security | You |
| ACC-05 | Available amount | 1. Compare the balance with the available amount on each account, including any below zero. | The available amount is never more than the customer can spend. | P2 | Boundary | You |
| ACC-06 | Refresh changes nothing | 1. Refresh the overview five times. 2. Open it in a second tab. | The balances stay the same in both tabs. | P2 | Resilience | You |

## 3. Opening accounts

**Mission:** explore opening accounts of each type and from each source, to discover money that is created, lost or put in the wrong place.

| ID | Test | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| OPEN-01 | Checking and savings | 1. Open a checking account. 2. Open a savings account. | Each gets a new number and appears on the overview with the right type. | P2 | Functional | Agent + you: *Opening a new account* |
| OPEN-02 | The opening deposit | 1. Note the source balance. 2. Open an account from it. 3. Compare both. | The source falls by exactly the amount the new account receives. The overall total is unchanged. | P1 | Security | You |
| OPEN-03 | Not enough money | 1. Choose a source with less than the minimum deposit. 2. Open an account. | It is refused with a clear reason, and no account is created. | P1 | Boundary | You |
| OPEN-04 | Double-click | 1. Double-click Open New Account. 2. Check the overview. | Only one account is opened, and one deposit is taken. | P1 | Resilience | You |

## 4. Money transfers

**Mission:** explore transfers with unusual amounts, accounts and timing, to discover money that moves wrongly.

| ID | Test | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| TRF-01 | A normal transfer | 1. Note both balances. 2. Transfer $10.00 to another of your accounts. 3. Check both. | One account falls by $10.00 and the other rises by $10.00. The total is unchanged. | P1 | Functional | You |
| TRF-02 | Zero and negative amounts | 1. Try 0. 2. Try -1. 3. Try -0.01. | Each is refused with a clear message. No balance changes. | P1 | Boundary | Agent: *Money transfer boundaries* |
| TRF-03 | More than the balance | 1. Transfer one cent more than the available amount. 2. Try 999999999. | It is refused, or an agreed overdraft is explained first. | P1 | Boundary | Agent + you: *Money transfer boundaries* |
| TRF-04 | Fractions of a cent | 1. Try 10.999. 2. Try 0.001. 3. Try 0.01. | More than two decimals is refused. If it is rounded, both accounts use the same figure. | P1 | Boundary | Agent + you: *Money transfer boundaries* |
| TRF-05 | Badly written amounts | 1. Leave it empty. 2. Try "ten", 1e3, 1,000 and $10. | Each is accepted correctly or refused clearly. There is never a server error. | P2 | Boundary | Agent + you: *Money transfer boundaries* |
| TRF-06 | Same account both sides | 1. Choose the same account for From and To. 2. Transfer $5.00. | It is refused, or changes nothing. | P2 | Boundary | You |
| TRF-07 | Submitted twice | 1. Double-click Transfer. 2. Refresh the confirmation. 3. Go back and submit again. | Money moves only once for each transfer the customer means to make. | P1 | Resilience | Agent + you: *Repeated payments* |
| TRF-08 | Two tabs at once | 1. Open the transfer page in two tabs. 2. In each, send more than half the balance. | The second is refused if there is not enough money left. | P1 | Resilience | You |

## 5. Bill payments

**Mission:** explore bill payments with unusual payees, account numbers and amounts, to discover payments that should have been stopped.

| ID | Test | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| PAY-01 | A normal payment | 1. Fill in every field. 2. Pay $20.00. 3. Check the balance and the history. | The confirmation names the payee, amount and account. The balance falls by $20.00 once. | P1 | Functional | You |
| PAY-02 | Account numbers differ | 1. Enter different numbers in Account and Verify Account. | It is refused, with the message beside the field. | P1 | Boundary | You |
| PAY-03 | Missing details | 1. Clear each field in turn and submit. | Each gets its own message. What you typed elsewhere is kept. | P2 | Boundary | Agent + you: *Bill payment inputs* |
| PAY-04 | Zero and negative payments | 1. Try 0. 2. Try -20. | Both are refused, and no money moves in either direction. | P1 | Boundary | Agent: *Bill payment inputs* |
| PAY-05 | More than the balance | 1. Pay more than the available amount. | It is refused with a clear reason. | P1 | Boundary | You |
| PAY-06 | Unusual names | 1. Try O'Brien. 2. Try Zoë. 3. Try 李小龍. 4. Try a very long name. | The name is kept exactly as typed in the confirmation and the history. | P2 | Boundary | Agent + you: *Bill payment inputs* |
| PAY-07 | Paid twice | 1. Double-click Send Payment. 2. Go back and send it again. | One click takes one payment. A repeat is clearly a new payment. | P1 | Resilience | Agent + you: *Repeated payments* |

## 6. Loans

**Mission:** explore loan requests at and beyond sensible limits, to discover lending that should be refused.

| ID | Test | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| LOAN-01 | A reasonable loan | 1. Ask for $100 with $20 down. 2. Check the overview. | A clear decision is given. If approved, the loan account appears and the down payment is taken once. | P2 | Functional | You |
| LOAN-02 | Zero and negative | 1. Try a loan of 0, then -100. 2. Try a down payment of -20. | All are refused with a clear message. | P1 | Boundary | Agent + you: *Loan request limits* |
| LOAN-03 | Down payment too large | 1. Put down more than the loan. 2. Put down more than the account holds. | Both are refused with the reason. | P1 | Boundary | You |
| LOAN-04 | Very large loan | 1. Ask for 999999999. | It is refused. There is no server error. | P2 | Boundary | Agent + you: *Loan request limits* |
| LOAN-05 | A refusal is explained | 1. Cause a refusal. 2. Read the message as a customer would. | It says why, in plain words. No account is created and no money is taken. | P2 | Navigation | You |

## 7. Transaction history and search

**Mission:** explore the history and every search, to discover records that are missing, duplicated or wrong.

| ID | Test | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| TXN-01 | Every movement is recorded | 1. Make one transfer and one payment. 2. Open the history of each account. | Each appears once, with the right date, amount and direction. | P1 | Functional | You |
| TXN-02 | Search by amount | 1. Search for an amount you moved. 2. Try 0, -1 and "ten". | Only matching records are listed. Bad input gets a clear message. | P2 | Functional | Agent + you: *Transaction search* |
| TXN-03 | Search by date | 1. Search for today. 2. Try 02-30-2026. 3. Try a future date. | The right records are listed. An impossible date is refused. | P2 | Boundary | Agent + you: *Transaction search* |
| TXN-04 | Search by date range | 1. Use a range that starts and ends today. 2. Put the end before the start. | Both end dates are included. A backwards range gets a clear message. | P2 | Boundary | You |
| TXN-05 | Search by transaction ID | 1. Search for a real ID of yours. 2. Try one that does not exist. | The right record is found. Otherwise the page says nothing was found. | P2 | Functional | Agent + you: *Transaction search* |
| TXN-06 | Filter an account's activity | 1. Filter by month. 2. Filter by credit, then debit. | Credits and debits together make up the full list. | P3 | Functional | You |

## 8. Customer details and privacy

**Mission:** explore how personal details are collected, changed and shown, to discover data that is exposed or damaged.

| ID | Test | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| CUST-01 | Registration checks | 1. Submit an empty form. 2. Use two different passwords. 3. Use a username that is taken. | Each problem has its own message. No customer is created. | P2 | Boundary | You |
| CUST-02 | Change contact details | 1. Note your details. 2. Change the phone number. 3. Sign out and in. 4. Put it back. | The change is saved, and nothing else changes. | P2 | Functional | You |
| CUST-03 | Clear required details | 1. Empty each field in Update Contact Info and save. | It is refused, and the old details are kept. | P2 | Boundary | You |
| CUST-04 | Private data on the page | 1. Look for your social security number or password on every page, in the address bar and in the page title. | Neither is ever shown in full. | P1 | Security | You |
| CUST-05 | Secure connection | 1. Check the padlock on every page. 2. Change https to http in the address. | Every page with personal data is served over https. | P1 | Security | You |

## 9. Navigation, accessibility and mobile

**Mission:** explore every page with a mouse, a keyboard and a small screen, to discover customers who are shut out.

| ID | Test | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| NAV-01 | Every link works | 1. Follow every menu, header and footer link except Admin Page. | Each opens the right page with no errors. | P2 | Navigation | Agent + you: *Landmark tour of the bank* |
| NAV-02 | Automatic accessibility scan | 1. Scan the overview, transfer and bill payment pages. | No WCAG 2.2 AA problems. | P2 | Navigation | Agent: *Bank accessibility sweep* |
| NAV-03 | Keyboard only | 1. Put the mouse away. 2. Sign in, transfer $1.00 and sign out. | Everything can be reached, in a sensible order, and you can always see where you are. | P1 | Navigation | You |
| NAV-04 | Screen reader | 1. Turn on a screen reader. 2. Fill in the bill payment form with a mistake. | Every field has a name, and the error is read out. | P2 | Navigation | You |
| NAV-05 | Small screen and zoom | 1. Use a phone-sized window. 2. Zoom to 200%. 3. Read the overview and make a transfer. | Nothing is cut off. Balances can be read without guessing which account they belong to. | P2 | Navigation | You |
| NAV-06 | Other browsers | 1. Repeat TRF-01 in Firefox and Edge. | The result is the same. | P3 | Navigation | You |

## 10. Resilience and errors

**Mission:** explore what happens when things go wrong part-way, to discover money left in doubt.

| ID | Test | Steps | Expected result | Priority | Type | Run by |
|---|---|---|---|---|---|---|
| RES-01 | Connection lost during a transfer | 1. Turn on offline mode in the browser's developer tools. 2. Select Transfer. 3. Go back online and check the balances. | You are told it did not go through. The balances agree with that message. | P1 | Resilience | You |
| RES-02 | Slow connection | 1. Slow the network in the developer tools. 2. Pay a bill. | The page shows it is working, and the button cannot be used twice. | P1 | Resilience | You |
| RES-03 | Signed out part-way | 1. Fill in a payment in one tab. 2. Log out in another. 3. Send the payment. | It is refused, you are asked to sign in, and no money moves. | P1 | Resilience | You |
| RES-04 | Helpful error messages | 1. Collect every error message you meet in the other sections. | Each says what went wrong and what to do. None shows code or a technical fault. | P2 | Navigation | You |
| RES-05 | No server or script errors | 1. Use every form with valid and invalid input. | There are no server errors (5xx) and no script errors. | P1 | Resilience | Agent: every banking approach |

---

## Suggested sessions

Run the riskiest areas first. Leave time in each session to follow anything odd.

| Session | Sections | Time | Why in this order |
|---|---|---:|---|
| 1 | 2 Accounts, 4 Transfers | 60 min | Wrong balances make every later result doubtful |
| 2 | 5 Bill payments, 3 Opening accounts | 60 min | Money leaving the customer |
| 3 | 1 Sign-in, 8 Customer details | 45 min | Access and personal data |
| 4 | 6 Loans, 7 History and search | 60 min | Uses the records made in sessions 1 and 2 |
| 5 | 10 Resilience | 45 min | Easier once you know normal behaviour |
| 6 | 9 Navigation, accessibility and mobile | 60 min | Covers every page seen so far |

**Short of time?** Run the P1 tests in sections 2, 4 and 5.

## Session record

Copy this for each session.

| Field | Notes |
|---|---|
| Session and tester | |
| Date, browser and device | |
| Sections and test IDs covered | |
| Balances at the start | |
| Balances at the end | |
| Difference explained by your transactions? | Yes / No |
| Findings (test ID, what happened, what you expected, screenshot) | |
| Questions and ideas for another session | |
| Not tested, and why | |

**A finding needs:** the test ID, exact steps and values, balances before and after, the expected and actual result, and a screenshot without your password. Use the [defect report template](../.github/ISSUE_TEMPLATE/defect_report.yml).

## Running the agent's part

1. Put `PARABANK_USERNAME` and `PARABANK_PASSWORD` in the `.env` file and restart the web app.
2. On the **Test packs** page choose **ParaBank demo bank**, open a section and select **Run the agent**. Or tick the approaches named in the grids on the **New run** page.
3. Read the results in **Reports**, then run the tests marked *You* and *Agent + you*.

**What the agent cannot do yet:** choose from drop-down lists (it uses the accounts each form preselects), act as a second customer, go offline, or use a phone-sized screen.
