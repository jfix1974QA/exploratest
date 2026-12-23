"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Server error 500 on POST /parabank/services_proxy/bank/requestLoan
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-c376390b',
    title='Server error 500 on POST /parabank/services_proxy/bank/requestLoan',
    target='parabank',
    oracle='http-5xx',
    rule='POST 500',
    severity='sev-high',
    start='/parabank/requestloan.htm',
    charter='bank-loan-request-limits',
    run='20261223-140621-7068',
    found_at='2026-12-23T14:18:16+00:00',
)


@pytest.mark.bug(fingerprint="fp-c376390b", severity="sev-high", oracle="http-5xx", target="parabank", around="Neighbouring value \"-1\" in \"the field\" instead of \"0\"")
def test_fp_c376390b_around_value_1() -> None:
    with around_replay(BUG, "Neighbouring value \"-1\" in \"the field\" instead of \"0\"", watch="bug") as page:
        page.locator("#amount").fill("10")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.goto("/parabank/requestloan.htm")
        page.locator("#amount").fill("-1")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).click()


@pytest.mark.bug(fingerprint="fp-c376390b", severity="sev-high", oracle="http-5xx", target="parabank", around="Neighbouring value \"1\" in \"the field\" instead of \"0\"")
def test_fp_c376390b_around_value_2() -> None:
    with around_replay(BUG, "Neighbouring value \"1\" in \"the field\" instead of \"0\"", watch="bug") as page:
        page.locator("#amount").fill("10")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.goto("/parabank/requestloan.htm")
        page.locator("#amount").fill("1")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).click()


@pytest.mark.bug(fingerprint="fp-c376390b", severity="sev-high", oracle="http-5xx", target="parabank", around="Neighbouring value \"100\" in \"the field\" instead of \"0\"")
def test_fp_c376390b_around_value_3() -> None:
    with around_replay(BUG, "Neighbouring value \"100\" in \"the field\" instead of \"0\"", watch="bug") as page:
        page.locator("#amount").fill("10")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.goto("/parabank/requestloan.htm")
        page.locator("#amount").fill("100")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).click()


@pytest.mark.bug(fingerprint="fp-c376390b", severity="sev-high", oracle="http-5xx", target="parabank", around="The steps done twice in a row")
def test_fp_c376390b_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.locator("#amount").fill("10")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.goto("/parabank/requestloan.htm")
        page.locator("#amount").fill("0")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).click()
        page.goto(BUG.start)
        page.locator("#amount").fill("10")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.goto("/parabank/requestloan.htm")
        page.locator("#amount").fill("0")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).click()


@pytest.mark.bug(fingerprint="fp-c376390b", severity="sev-high", oracle="http-5xx", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_c376390b_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.locator("#amount").fill("10")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.goto("/parabank/requestloan.htm")
        page.locator("#amount").fill("0")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).click()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-c376390b", severity="sev-high", oracle="http-5xx", target="parabank", around="The same steps with every check watching")
def test_fp_c376390b_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.locator("#amount").fill("10")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.goto("/parabank/requestloan.htm")
        page.locator("#amount").fill("0")
        page.locator("#downPayment").fill("10")
        page.get_by_role("button", name="Apply Now", exact=True).click()
