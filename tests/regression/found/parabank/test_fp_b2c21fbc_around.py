"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Server error 500 on GET /parabank/billpay.htm
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-b2c21fbc',
    title='Server error 500 on GET /parabank/billpay.htm',
    target='parabank',
    oracle='http-5xx',
    rule='GET 500',
    severity='sev-high',
    start='/parabank/transfer.htm',
    charter='bank-multiple-reconciliation',
    run='20261223-083537-ea08',
    found_at='2026-12-23T08:40:11+00:00',
)


@pytest.mark.bug(fingerprint="fp-b2c21fbc", severity="sev-high", oracle="http-5xx", target="parabank", around="The steps done twice in a row")
def test_fp_b2c21fbc_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        # edited: the crash needs this transfer, which an earlier session had made when the bug was found
        page.locator("#amount").fill("10.999")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.goto("/parabank/overview.htm")
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.goto(BUG.start)
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.goto("/parabank/overview.htm")
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()


@pytest.mark.bug(fingerprint="fp-b2c21fbc", severity="sev-high", oracle="http-5xx", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_b2c21fbc_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        # edited: the crash needs this transfer, which an earlier session had made when the bug was found
        page.locator("#amount").fill("10.999")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.goto("/parabank/overview.htm")
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-b2c21fbc", severity="sev-high", oracle="http-5xx", target="parabank", around="The same steps with every check watching")
def test_fp_b2c21fbc_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        # edited: the crash needs this transfer, which an earlier session had made when the bug was found
        page.locator("#amount").fill("10.999")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.goto("/parabank/overview.htm")
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
