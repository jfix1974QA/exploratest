"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Accessibility (serious): Elements must meet minimum color contrast ratio thresholds
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-83db8ae2',
    title='Accessibility (serious): Elements must meet minimum color contrast ratio thresholds',
    target='parabank',
    oracle='accessibility',
    rule='color-contrast',
    severity='sev-medium',
    start='/parabank/overview.htm',
    charter='bank-accessibility',
    run='20261223-083537-ea08',
    found_at='2026-12-23T08:40:11+00:00',
)


@pytest.mark.bug(fingerprint="fp-83db8ae2", severity="sev-medium", oracle="accessibility", target="parabank", around="The steps done twice in a row")
def test_fp_83db8ae2_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.locator("a >> nth=3").click()
        page.locator("a >> nth=23").click()
        page.locator("a >> nth=32").click()
        page.goto("/parabank/transfer.htm")
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Home", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.locator("a >> nth=24").click()
        page.get_by_role("link", name="home", exact=True).click()
        page.get_by_role("link", name="New! Online Account Transfers", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="http://localhost:8080/parabank/api-docs/index.html", exact=True).click()
        page.goto(BUG.start)
        page.locator("a >> nth=3").click()
        page.locator("a >> nth=23").click()
        page.locator("a >> nth=32").click()
        page.goto("/parabank/transfer.htm")
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Home", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.locator("a >> nth=24").click()
        page.get_by_role("link", name="home", exact=True).click()
        page.get_by_role("link", name="New! Online Account Transfers", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="http://localhost:8080/parabank/api-docs/index.html", exact=True).click()


@pytest.mark.bug(fingerprint="fp-83db8ae2", severity="sev-medium", oracle="accessibility", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_83db8ae2_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.locator("a >> nth=3").click()
        page.locator("a >> nth=23").click()
        page.locator("a >> nth=32").click()
        page.goto("/parabank/transfer.htm")
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Home", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.locator("a >> nth=24").click()
        page.get_by_role("link", name="home", exact=True).click()
        page.get_by_role("link", name="New! Online Account Transfers", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="http://localhost:8080/parabank/api-docs/index.html", exact=True).click()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-83db8ae2", severity="sev-medium", oracle="accessibility", target="parabank", around="The same steps with every check watching")
def test_fp_83db8ae2_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.locator("a >> nth=3").click()
        page.locator("a >> nth=23").click()
        page.locator("a >> nth=32").click()
        page.goto("/parabank/transfer.htm")
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Home", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.locator("a >> nth=24").click()
        page.get_by_role("link", name="home", exact=True).click()
        page.get_by_role("link", name="New! Online Account Transfers", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="http://localhost:8080/parabank/api-docs/index.html", exact=True).click()
