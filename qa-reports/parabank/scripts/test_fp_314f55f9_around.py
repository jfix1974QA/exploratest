"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Bank maths: Bill payment of $0.00 was accepted
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-314f55f9',
    title='Bank maths: Bill payment of $0.00 was accepted',
    target='parabank',
    oracle='bank-math',
    rule='only-positive-amounts-move',
    severity='sev-high',
    start='/parabank/billpay.htm',
    charter='bank-bill-payment-inputs',
    run='20261225-040016-7281',
    found_at='2026-12-25T04:08:47+00:00',
)


@pytest.mark.bug(fingerprint="fp-314f55f9", severity="sev-high", oracle="bank-math", target="parabank", around="Neighbouring value \"-1\" in \"the field\" instead of \"0\"")
def test_fp_314f55f9_around_value_1() -> None:
    with around_replay(BUG, "Neighbouring value \"-1\" in \"the field\" instead of \"0\"", watch="bug") as page:
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("Test Buyer")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#\\30 78364fc-b866-4642-a426-d165b556cc12").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10")
        page.get_by_role("button", name="Send Payment", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("Test Buyer")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#\\35 e4c4e6d-2b21-43f7-8308-362ae8fb705b").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("-1")
        page.get_by_role("button", name="Send Payment", exact=True).click()


@pytest.mark.bug(fingerprint="fp-314f55f9", severity="sev-high", oracle="bank-math", target="parabank", around="Neighbouring value \"1\" in \"the field\" instead of \"0\"")
def test_fp_314f55f9_around_value_2() -> None:
    with around_replay(BUG, "Neighbouring value \"1\" in \"the field\" instead of \"0\"", watch="bug") as page:
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("Test Buyer")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#\\30 78364fc-b866-4642-a426-d165b556cc12").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10")
        page.get_by_role("button", name="Send Payment", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("Test Buyer")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#\\35 e4c4e6d-2b21-43f7-8308-362ae8fb705b").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("1")
        page.get_by_role("button", name="Send Payment", exact=True).click()


@pytest.mark.bug(fingerprint="fp-314f55f9", severity="sev-high", oracle="bank-math", target="parabank", around="Neighbouring value \"100\" in \"the field\" instead of \"0\"")
def test_fp_314f55f9_around_value_3() -> None:
    with around_replay(BUG, "Neighbouring value \"100\" in \"the field\" instead of \"0\"", watch="bug") as page:
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("Test Buyer")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#\\30 78364fc-b866-4642-a426-d165b556cc12").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10")
        page.get_by_role("button", name="Send Payment", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("Test Buyer")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#\\35 e4c4e6d-2b21-43f7-8308-362ae8fb705b").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("100")
        page.get_by_role("button", name="Send Payment", exact=True).click()


@pytest.mark.bug(fingerprint="fp-314f55f9", severity="sev-high", oracle="bank-math", target="parabank", around="The steps done twice in a row")
def test_fp_314f55f9_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("Test Buyer")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#\\30 78364fc-b866-4642-a426-d165b556cc12").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10")
        page.get_by_role("button", name="Send Payment", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("Test Buyer")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#\\35 e4c4e6d-2b21-43f7-8308-362ae8fb705b").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("0")
        page.get_by_role("button", name="Send Payment", exact=True).click()
        page.goto(BUG.start)
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("Test Buyer")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#\\30 78364fc-b866-4642-a426-d165b556cc12").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10")
        page.get_by_role("button", name="Send Payment", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("Test Buyer")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#\\35 e4c4e6d-2b21-43f7-8308-362ae8fb705b").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("0")
        page.get_by_role("button", name="Send Payment", exact=True).click()


@pytest.mark.bug(fingerprint="fp-314f55f9", severity="sev-high", oracle="bank-math", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_314f55f9_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("Test Buyer")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#\\30 78364fc-b866-4642-a426-d165b556cc12").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10")
        page.get_by_role("button", name="Send Payment", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("Test Buyer")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#\\35 e4c4e6d-2b21-43f7-8308-362ae8fb705b").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("0")
        page.get_by_role("button", name="Send Payment", exact=True).click()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-314f55f9", severity="sev-high", oracle="bank-math", target="parabank", around="The same steps with every check watching")
def test_fp_314f55f9_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("Test Buyer")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#\\30 78364fc-b866-4642-a426-d165b556cc12").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("10")
        page.get_by_role("button", name="Send Payment", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"payee.name\"]").fill("Test Buyer")
        page.locator("form >> nth=0 >> input[name=\"payee.address.street\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.city\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.state\"]").fill("10")
        page.locator("form >> nth=0 >> input[name=\"payee.address.zipCode\"]").fill("10")
        page.locator("#\\35 e4c4e6d-2b21-43f7-8308-362ae8fb705b").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"payee.accountNumber\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"verifyAccount\"]").fill("12345")
        page.locator("form >> nth=0 >> input[name=\"amount\"]").fill("0")
        page.get_by_role("button", name="Send Payment", exact=True).click()
