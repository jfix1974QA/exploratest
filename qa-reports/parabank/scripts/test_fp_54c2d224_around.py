"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: FI05: Transfer of $10.00 was submitted once, but carried out 2 times
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-54c2d224',
    title='FI05: Transfer of $10.00 was submitted once, but carried out 2 times',
    target='parabank',
    oracle='ledger',
    rule='no-duplicates',
    severity='sev-critical',
    start='/parabank/billpay.htm',
    charter='bank-repeated-payments',
    run='20261224-160018-6145',
    found_at='2026-12-24T16:10:24+00:00',
)


@pytest.mark.bug(fingerprint="fp-54c2d224", severity="sev-critical", oracle="ledger", target="parabank", around="Neighbouring value \"9\" in \"the field\" instead of \"10\"")
def test_fp_54c2d224_around_value_1() -> None:
    with around_replay(BUG, "Neighbouring value \"9\" in \"the field\" instead of \"10\"", watch="bug") as page:
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#ad5549ee-785d-4dba-895e-a7ca6ad11111").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10")
        page.get_by_role("button", name="Send Payment", exact=True).dblclick()
        page.locator("a >> nth=19").click()
        page.goto("/parabank/transfer.htm")
        page.locator("#amount").fill("9")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).dblclick()


@pytest.mark.bug(fingerprint="fp-54c2d224", severity="sev-critical", oracle="ledger", target="parabank", around="Neighbouring value \"11\" in \"the field\" instead of \"10\"")
def test_fp_54c2d224_around_value_2() -> None:
    with around_replay(BUG, "Neighbouring value \"11\" in \"the field\" instead of \"10\"", watch="bug") as page:
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#ad5549ee-785d-4dba-895e-a7ca6ad11111").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10")
        page.get_by_role("button", name="Send Payment", exact=True).dblclick()
        page.locator("a >> nth=19").click()
        page.goto("/parabank/transfer.htm")
        page.locator("#amount").fill("11")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).dblclick()


@pytest.mark.bug(fingerprint="fp-54c2d224", severity="sev-critical", oracle="ledger", target="parabank", around="Neighbouring value \"0\" in \"the field\" instead of \"10\"")
def test_fp_54c2d224_around_value_3() -> None:
    with around_replay(BUG, "Neighbouring value \"0\" in \"the field\" instead of \"10\"", watch="bug") as page:
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#ad5549ee-785d-4dba-895e-a7ca6ad11111").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10")
        page.get_by_role("button", name="Send Payment", exact=True).dblclick()
        page.locator("a >> nth=19").click()
        page.goto("/parabank/transfer.htm")
        page.locator("#amount").fill("0")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).dblclick()


@pytest.mark.bug(fingerprint="fp-54c2d224", severity="sev-critical", oracle="ledger", target="parabank", around="Neighbouring value \"-1\" in \"the field\" instead of \"10\"")
def test_fp_54c2d224_around_value_4() -> None:
    with around_replay(BUG, "Neighbouring value \"-1\" in \"the field\" instead of \"10\"", watch="bug") as page:
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#ad5549ee-785d-4dba-895e-a7ca6ad11111").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10")
        page.get_by_role("button", name="Send Payment", exact=True).dblclick()
        page.locator("a >> nth=19").click()
        page.goto("/parabank/transfer.htm")
        page.locator("#amount").fill("-1")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).dblclick()


@pytest.mark.bug(fingerprint="fp-54c2d224", severity="sev-critical", oracle="ledger", target="parabank", around="The steps done twice in a row")
def test_fp_54c2d224_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#ad5549ee-785d-4dba-895e-a7ca6ad11111").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10")
        page.get_by_role("button", name="Send Payment", exact=True).dblclick()
        page.locator("a >> nth=19").click()
        page.goto("/parabank/transfer.htm")
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).dblclick()
        page.goto(BUG.start)
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#ad5549ee-785d-4dba-895e-a7ca6ad11111").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10")
        page.get_by_role("button", name="Send Payment", exact=True).dblclick()
        page.locator("a >> nth=19").click()
        page.goto("/parabank/transfer.htm")
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).dblclick()


@pytest.mark.bug(fingerprint="fp-54c2d224", severity="sev-critical", oracle="ledger", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_54c2d224_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#ad5549ee-785d-4dba-895e-a7ca6ad11111").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10")
        page.get_by_role("button", name="Send Payment", exact=True).dblclick()
        page.locator("a >> nth=19").click()
        page.goto("/parabank/transfer.htm")
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).dblclick()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-54c2d224", severity="sev-critical", oracle="ledger", target="parabank", around="The same steps with every check watching")
def test_fp_54c2d224_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#ad5549ee-785d-4dba-895e-a7ca6ad11111").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10")
        page.get_by_role("button", name="Send Payment", exact=True).dblclick()
        page.locator("a >> nth=19").click()
        page.goto("/parabank/transfer.htm")
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).dblclick()
