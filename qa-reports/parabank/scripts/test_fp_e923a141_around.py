"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Accessibility (critical): Form elements must have labels
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-e923a141',
    title='Accessibility (critical): Form elements must have labels',
    target='parabank',
    oracle='accessibility',
    rule='label',
    severity='sev-high',
    start='/parabank/overview.htm',
    charter='bank-accessibility',
    run='20261223-160001-e3e8',
    found_at='2026-12-23T16:07:12+00:00',
)


@pytest.mark.bug(fingerprint="fp-e923a141", severity="sev-high", oracle="accessibility", target="parabank", around="Neighbouring value \"test\" in \"the field\" instead of \"Test\"")
def test_fp_e923a141_around_value_1() -> None:
    with around_replay(BUG, "Neighbouring value \"test\" in \"the field\" instead of \"Test\"", watch="bug") as page:
        page.get_by_role("link", name="12900", exact=True).click()
        page.get_by_role("button", name="Go", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.locator("a >> nth=23").click()
        page.goto("/parabank/transfer.htm")
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="12345", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.locator("a >> nth=2").click()
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="New! Online Account Transfers", exact=True).click()
        page.get_by_role("link", name="contact", exact=True).click()
        page.locator("#name").fill("Test Buyer")
        page.locator("#email").fill("buyer@example.test")
        page.locator("#phone").fill("test")
        page.locator("#message").fill("Test")
        page.get_by_role("button", name="Send to Customer Care", exact=True).click()
        page.goto("/parabank/billpay.htm")


@pytest.mark.bug(fingerprint="fp-e923a141", severity="sev-high", oracle="accessibility", target="parabank", around="Neighbouring value \" Test \" in \"the field\" instead of \"Test\"")
def test_fp_e923a141_around_value_2() -> None:
    with around_replay(BUG, "Neighbouring value \" Test \" in \"the field\" instead of \"Test\"", watch="bug") as page:
        page.get_by_role("link", name="12900", exact=True).click()
        page.get_by_role("button", name="Go", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.locator("a >> nth=23").click()
        page.goto("/parabank/transfer.htm")
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="12345", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.locator("a >> nth=2").click()
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="New! Online Account Transfers", exact=True).click()
        page.get_by_role("link", name="contact", exact=True).click()
        page.locator("#name").fill("Test Buyer")
        page.locator("#email").fill("buyer@example.test")
        page.locator("#phone").fill(" Test ")
        page.locator("#message").fill("Test")
        page.get_by_role("button", name="Send to Customer Care", exact=True).click()
        page.goto("/parabank/billpay.htm")


@pytest.mark.bug(fingerprint="fp-e923a141", severity="sev-high", oracle="accessibility", target="parabank", around="Neighbouring value \"TestTest\" in \"the field\" instead of \"Test\"")
def test_fp_e923a141_around_value_3() -> None:
    with around_replay(BUG, "Neighbouring value \"TestTest\" in \"the field\" instead of \"Test\"", watch="bug") as page:
        page.get_by_role("link", name="12900", exact=True).click()
        page.get_by_role("button", name="Go", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.locator("a >> nth=23").click()
        page.goto("/parabank/transfer.htm")
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="12345", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.locator("a >> nth=2").click()
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="New! Online Account Transfers", exact=True).click()
        page.get_by_role("link", name="contact", exact=True).click()
        page.locator("#name").fill("Test Buyer")
        page.locator("#email").fill("buyer@example.test")
        page.locator("#phone").fill("TestTest")
        page.locator("#message").fill("Test")
        page.get_by_role("button", name="Send to Customer Care", exact=True).click()
        page.goto("/parabank/billpay.htm")


@pytest.mark.bug(fingerprint="fp-e923a141", severity="sev-high", oracle="accessibility", target="parabank", around="Neighbouring value \"\" in \"the field\" instead of \"Test\"")
def test_fp_e923a141_around_value_4() -> None:
    with around_replay(BUG, "Neighbouring value \"\" in \"the field\" instead of \"Test\"", watch="bug") as page:
        page.get_by_role("link", name="12900", exact=True).click()
        page.get_by_role("button", name="Go", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.locator("a >> nth=23").click()
        page.goto("/parabank/transfer.htm")
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="12345", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.locator("a >> nth=2").click()
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="New! Online Account Transfers", exact=True).click()
        page.get_by_role("link", name="contact", exact=True).click()
        page.locator("#name").fill("Test Buyer")
        page.locator("#email").fill("buyer@example.test")
        page.locator("#phone").fill("")
        page.locator("#message").fill("Test")
        page.get_by_role("button", name="Send to Customer Care", exact=True).click()
        page.goto("/parabank/billpay.htm")


@pytest.mark.bug(fingerprint="fp-e923a141", severity="sev-high", oracle="accessibility", target="parabank", around="The steps done twice in a row")
def test_fp_e923a141_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.get_by_role("link", name="12900", exact=True).click()
        page.get_by_role("button", name="Go", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.locator("a >> nth=23").click()
        page.goto("/parabank/transfer.htm")
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="12345", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.locator("a >> nth=2").click()
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="New! Online Account Transfers", exact=True).click()
        page.get_by_role("link", name="contact", exact=True).click()
        page.locator("#name").fill("Test Buyer")
        page.locator("#email").fill("buyer@example.test")
        page.locator("#phone").fill("Test")
        page.locator("#message").fill("Test")
        page.get_by_role("button", name="Send to Customer Care", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.goto(BUG.start)
        page.get_by_role("link", name="12900", exact=True).click()
        page.get_by_role("button", name="Go", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.locator("a >> nth=23").click()
        page.goto("/parabank/transfer.htm")
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="12345", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.locator("a >> nth=2").click()
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="New! Online Account Transfers", exact=True).click()
        page.get_by_role("link", name="contact", exact=True).click()
        page.locator("#name").fill("Test Buyer")
        page.locator("#email").fill("buyer@example.test")
        page.locator("#phone").fill("Test")
        page.locator("#message").fill("Test")
        page.get_by_role("button", name="Send to Customer Care", exact=True).click()
        page.goto("/parabank/billpay.htm")


@pytest.mark.bug(fingerprint="fp-e923a141", severity="sev-high", oracle="accessibility", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_e923a141_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.get_by_role("link", name="12900", exact=True).click()
        page.get_by_role("button", name="Go", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.locator("a >> nth=23").click()
        page.goto("/parabank/transfer.htm")
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="12345", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.locator("a >> nth=2").click()
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="New! Online Account Transfers", exact=True).click()
        page.get_by_role("link", name="contact", exact=True).click()
        page.locator("#name").fill("Test Buyer")
        page.locator("#email").fill("buyer@example.test")
        page.locator("#phone").fill("Test")
        page.locator("#message").fill("Test")
        page.get_by_role("button", name="Send to Customer Care", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-e923a141", severity="sev-high", oracle="accessibility", target="parabank", around="The same steps with every check watching")
def test_fp_e923a141_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.get_by_role("link", name="12900", exact=True).click()
        page.get_by_role("button", name="Go", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.locator("a >> nth=23").click()
        page.goto("/parabank/transfer.htm")
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="12345", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.locator("a >> nth=2").click()
        page.get_by_role("link", name="Home", exact=True).click()
        page.get_by_role("link", name="New! Online Account Transfers", exact=True).click()
        page.get_by_role("link", name="contact", exact=True).click()
        page.locator("#name").fill("Test Buyer")
        page.locator("#email").fill("buyer@example.test")
        page.locator("#phone").fill("Test")
        page.locator("#message").fill("Test")
        page.get_by_role("button", name="Send to Customer Care", exact=True).click()
        page.goto("/parabank/billpay.htm")
