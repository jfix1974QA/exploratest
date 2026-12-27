"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Console error: Server returned timeout: Server timeout
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-3b7d0666',
    title='Console error: Server returned timeout: Server timeout',
    target='parabank',
    oracle='console-errors',
    rule='Server returned timeout: Server timeout',
    severity='sev-low',
    start='/parabank/transfer.htm',
    charter='bank-decimal-precision',
    run='20261223-160001-e3e8',
    found_at='2026-12-23T16:07:12+00:00',
)


@pytest.mark.bug(fingerprint="fp-3b7d0666", severity="sev-low", oracle="console-errors", target="parabank", around="Neighbouring value \"10.09\" in \"the field\" instead of \"10.10\"")
def test_fp_3b7d0666_around_value_1() -> None:
    with around_replay(BUG, "Neighbouring value \"10.09\" in \"the field\" instead of \"10.10\"", watch="bug") as page:
        page.locator("#amount").fill("10.10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="ParaBank Is Now Re-Opened", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10.10")
        page.locator("#\\31 7bfb31d-38fd-449d-b164-fb4abb232fdc").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10.09")
        page.get_by_role("button", name="Send Payment", exact=True).click()


@pytest.mark.bug(fingerprint="fp-3b7d0666", severity="sev-low", oracle="console-errors", target="parabank", around="Neighbouring value \"10.11\" in \"the field\" instead of \"10.10\"")
def test_fp_3b7d0666_around_value_2() -> None:
    with around_replay(BUG, "Neighbouring value \"10.11\" in \"the field\" instead of \"10.10\"", watch="bug") as page:
        page.locator("#amount").fill("10.10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="ParaBank Is Now Re-Opened", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10.10")
        page.locator("#\\31 7bfb31d-38fd-449d-b164-fb4abb232fdc").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10.11")
        page.get_by_role("button", name="Send Payment", exact=True).click()


@pytest.mark.bug(fingerprint="fp-3b7d0666", severity="sev-low", oracle="console-errors", target="parabank", around="Neighbouring value \"0\" in \"the field\" instead of \"10.10\"")
def test_fp_3b7d0666_around_value_3() -> None:
    with around_replay(BUG, "Neighbouring value \"0\" in \"the field\" instead of \"10.10\"", watch="bug") as page:
        page.locator("#amount").fill("10.10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="ParaBank Is Now Re-Opened", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10.10")
        page.locator("#\\31 7bfb31d-38fd-449d-b164-fb4abb232fdc").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("0")
        page.get_by_role("button", name="Send Payment", exact=True).click()


@pytest.mark.bug(fingerprint="fp-3b7d0666", severity="sev-low", oracle="console-errors", target="parabank", around="Neighbouring value \"-0.01\" in \"the field\" instead of \"10.10\"")
def test_fp_3b7d0666_around_value_4() -> None:
    with around_replay(BUG, "Neighbouring value \"-0.01\" in \"the field\" instead of \"10.10\"", watch="bug") as page:
        page.locator("#amount").fill("10.10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="ParaBank Is Now Re-Opened", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10.10")
        page.locator("#\\31 7bfb31d-38fd-449d-b164-fb4abb232fdc").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("-0.01")
        page.get_by_role("button", name="Send Payment", exact=True).click()


@pytest.mark.bug(fingerprint="fp-3b7d0666", severity="sev-low", oracle="console-errors", target="parabank", around="The steps done twice in a row")
def test_fp_3b7d0666_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.locator("#amount").fill("10.10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="ParaBank Is Now Re-Opened", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10.10")
        page.locator("#\\31 7bfb31d-38fd-449d-b164-fb4abb232fdc").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10.10")
        page.get_by_role("button", name="Send Payment", exact=True).click()
        page.goto(BUG.start)
        page.locator("#amount").fill("10.10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="ParaBank Is Now Re-Opened", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10.10")
        page.locator("#\\31 7bfb31d-38fd-449d-b164-fb4abb232fdc").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10.10")
        page.get_by_role("button", name="Send Payment", exact=True).click()


@pytest.mark.bug(fingerprint="fp-3b7d0666", severity="sev-low", oracle="console-errors", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_3b7d0666_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.locator("#amount").fill("10.10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="ParaBank Is Now Re-Opened", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10.10")
        page.locator("#\\31 7bfb31d-38fd-449d-b164-fb4abb232fdc").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10.10")
        page.get_by_role("button", name="Send Payment", exact=True).click()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-3b7d0666", severity="sev-low", oracle="console-errors", target="parabank", around="The same steps with every check watching")
def test_fp_3b7d0666_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.locator("#amount").fill("10.10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="ParaBank Is Now Re-Opened", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10.10")
        page.locator("#\\31 7bfb31d-38fd-449d-b164-fb4abb232fdc").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("10.10")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10.10")
        page.get_by_role("button", name="Send Payment", exact=True).click()
