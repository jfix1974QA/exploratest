"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Accessibility (critical): Form elements must have labels
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-1db776bc',
    title='Accessibility (critical): Form elements must have labels',
    target='parabank',
    oracle='accessibility',
    rule='label',
    severity='sev-high',
    start='/parabank/overview.htm',
    charter='bank-accessibility',
    run='20261226-040002-eaa0',
    found_at='2026-12-26T04:08:52+00:00',
)


@pytest.mark.bug(fingerprint="fp-1db776bc", severity="sev-high", oracle="accessibility", target="parabank", around="Neighbouring value \"test\" in \"the field\" instead of \"Test\"")
def test_fp_1db776bc_around_value_1() -> None:
    with around_replay(BUG, "Neighbouring value \"test\" in \"the field\" instead of \"Test\"", watch="bug") as page:
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.locator("#name").fill("Test Buyer")
        page.locator("#email").fill("buyer@example.test")
        page.locator("#phone").fill("Test")
        page.locator("#message").fill("test")
        page.get_by_role("button", name="Send to Customer Care", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="13344", exact=True).click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("a >> nth=3").click()
        page.locator("a >> nth=25").click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.goto("/parabank/overview.htm")
        page.get_by_role("link", name="home", exact=True).click()
        page.locator("a >> nth=31").click()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()


@pytest.mark.bug(fingerprint="fp-1db776bc", severity="sev-high", oracle="accessibility", target="parabank", around="Neighbouring value \" Test \" in \"the field\" instead of \"Test\"")
def test_fp_1db776bc_around_value_2() -> None:
    with around_replay(BUG, "Neighbouring value \" Test \" in \"the field\" instead of \"Test\"", watch="bug") as page:
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.locator("#name").fill("Test Buyer")
        page.locator("#email").fill("buyer@example.test")
        page.locator("#phone").fill("Test")
        page.locator("#message").fill(" Test ")
        page.get_by_role("button", name="Send to Customer Care", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="13344", exact=True).click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("a >> nth=3").click()
        page.locator("a >> nth=25").click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.goto("/parabank/overview.htm")
        page.get_by_role("link", name="home", exact=True).click()
        page.locator("a >> nth=31").click()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()


@pytest.mark.bug(fingerprint="fp-1db776bc", severity="sev-high", oracle="accessibility", target="parabank", around="Neighbouring value \"TestTest\" in \"the field\" instead of \"Test\"")
def test_fp_1db776bc_around_value_3() -> None:
    with around_replay(BUG, "Neighbouring value \"TestTest\" in \"the field\" instead of \"Test\"", watch="bug") as page:
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.locator("#name").fill("Test Buyer")
        page.locator("#email").fill("buyer@example.test")
        page.locator("#phone").fill("Test")
        page.locator("#message").fill("TestTest")
        page.get_by_role("button", name="Send to Customer Care", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="13344", exact=True).click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("a >> nth=3").click()
        page.locator("a >> nth=25").click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.goto("/parabank/overview.htm")
        page.get_by_role("link", name="home", exact=True).click()
        page.locator("a >> nth=31").click()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()


@pytest.mark.bug(fingerprint="fp-1db776bc", severity="sev-high", oracle="accessibility", target="parabank", around="Neighbouring value \"\" in \"the field\" instead of \"Test\"")
def test_fp_1db776bc_around_value_4() -> None:
    with around_replay(BUG, "Neighbouring value \"\" in \"the field\" instead of \"Test\"", watch="bug") as page:
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.locator("#name").fill("Test Buyer")
        page.locator("#email").fill("buyer@example.test")
        page.locator("#phone").fill("Test")
        page.locator("#message").fill("")
        page.get_by_role("button", name="Send to Customer Care", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="13344", exact=True).click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("a >> nth=3").click()
        page.locator("a >> nth=25").click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.goto("/parabank/overview.htm")
        page.get_by_role("link", name="home", exact=True).click()
        page.locator("a >> nth=31").click()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()


@pytest.mark.bug(fingerprint="fp-1db776bc", severity="sev-high", oracle="accessibility", target="parabank", around="The steps done twice in a row")
def test_fp_1db776bc_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.locator("#name").fill("Test Buyer")
        page.locator("#email").fill("buyer@example.test")
        page.locator("#phone").fill("Test")
        page.locator("#message").fill("Test")
        page.get_by_role("button", name="Send to Customer Care", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="13344", exact=True).click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("a >> nth=3").click()
        page.locator("a >> nth=25").click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.goto("/parabank/overview.htm")
        page.get_by_role("link", name="home", exact=True).click()
        page.locator("a >> nth=31").click()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.goto(BUG.start)
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.locator("#name").fill("Test Buyer")
        page.locator("#email").fill("buyer@example.test")
        page.locator("#phone").fill("Test")
        page.locator("#message").fill("Test")
        page.get_by_role("button", name="Send to Customer Care", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="13344", exact=True).click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("a >> nth=3").click()
        page.locator("a >> nth=25").click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.goto("/parabank/overview.htm")
        page.get_by_role("link", name="home", exact=True).click()
        page.locator("a >> nth=31").click()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()


@pytest.mark.bug(fingerprint="fp-1db776bc", severity="sev-high", oracle="accessibility", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_1db776bc_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.locator("#name").fill("Test Buyer")
        page.locator("#email").fill("buyer@example.test")
        page.locator("#phone").fill("Test")
        page.locator("#message").fill("Test")
        page.get_by_role("button", name="Send to Customer Care", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="13344", exact=True).click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("a >> nth=3").click()
        page.locator("a >> nth=25").click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.goto("/parabank/overview.htm")
        page.get_by_role("link", name="home", exact=True).click()
        page.locator("a >> nth=31").click()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-1db776bc", severity="sev-high", oracle="accessibility", target="parabank", around="The same steps with every check watching")
def test_fp_1db776bc_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.locator("#name").fill("Test Buyer")
        page.locator("#email").fill("buyer@example.test")
        page.locator("#phone").fill("Test")
        page.locator("#message").fill("Test")
        page.get_by_role("button", name="Send to Customer Care", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="13344", exact=True).click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("a >> nth=3").click()
        page.locator("a >> nth=25").click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.goto("/parabank/overview.htm")
        page.get_by_role("link", name="home", exact=True).click()
        page.locator("a >> nth=31").click()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
