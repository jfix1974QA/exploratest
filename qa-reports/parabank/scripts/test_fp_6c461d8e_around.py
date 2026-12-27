"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: FI05: New account was submitted once, but carried out 2 times
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-6c461d8e',
    title='FI05: New account was submitted once, but carried out 2 times',
    target='parabank',
    oracle='ledger',
    rule='no-duplicates',
    severity='sev-critical',
    start='/parabank/billpay.htm',
    charter='bank-repeated-payments',
    run='20261225-160012-eb69',
    found_at='2026-12-25T16:07:47+00:00',
)


@pytest.mark.bug(fingerprint="fp-6c461d8e", severity="sev-critical", oracle="ledger", target="parabank", around="Neighbouring value \"9\" in \"the field\" instead of \"10\"")
def test_fp_6c461d8e_around_value_1() -> None:
    with around_replay(BUG, "Neighbouring value \"9\" in \"the field\" instead of \"10\"", watch="bug") as page:
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#downPayment").fill("9")
        page.get_by_role("button", name="Apply Now", exact=True).dblclick()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("button", name="Open New Account", exact=True).dblclick()


@pytest.mark.bug(fingerprint="fp-6c461d8e", severity="sev-critical", oracle="ledger", target="parabank", around="Neighbouring value \"11\" in \"the field\" instead of \"10\"")
def test_fp_6c461d8e_around_value_2() -> None:
    with around_replay(BUG, "Neighbouring value \"11\" in \"the field\" instead of \"10\"", watch="bug") as page:
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#downPayment").fill("11")
        page.get_by_role("button", name="Apply Now", exact=True).dblclick()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("button", name="Open New Account", exact=True).dblclick()


@pytest.mark.bug(fingerprint="fp-6c461d8e", severity="sev-critical", oracle="ledger", target="parabank", around="Neighbouring value \"0\" in \"the field\" instead of \"10\"")
def test_fp_6c461d8e_around_value_3() -> None:
    with around_replay(BUG, "Neighbouring value \"0\" in \"the field\" instead of \"10\"", watch="bug") as page:
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#downPayment").fill("0")
        page.get_by_role("button", name="Apply Now", exact=True).dblclick()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("button", name="Open New Account", exact=True).dblclick()


@pytest.mark.bug(fingerprint="fp-6c461d8e", severity="sev-critical", oracle="ledger", target="parabank", around="Neighbouring value \"-1\" in \"the field\" instead of \"10\"")
def test_fp_6c461d8e_around_value_4() -> None:
    with around_replay(BUG, "Neighbouring value \"-1\" in \"the field\" instead of \"10\"", watch="bug") as page:
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#downPayment").fill("-1")
        page.get_by_role("button", name="Apply Now", exact=True).dblclick()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("button", name="Open New Account", exact=True).dblclick()


@pytest.mark.bug(fingerprint="fp-6c461d8e", severity="sev-critical", oracle="ledger", target="parabank", around="The steps done twice in a row")
def test_fp_6c461d8e_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).dblclick()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("button", name="Open New Account", exact=True).dblclick()
        page.goto(BUG.start)
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).dblclick()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("button", name="Open New Account", exact=True).dblclick()


@pytest.mark.bug(fingerprint="fp-6c461d8e", severity="sev-critical", oracle="ledger", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_6c461d8e_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).dblclick()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("button", name="Open New Account", exact=True).dblclick()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-6c461d8e", severity="sev-critical", oracle="ledger", target="parabank", around="The same steps with every check watching")
def test_fp_6c461d8e_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).dblclick()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("button", name="Open New Account", exact=True).dblclick()
