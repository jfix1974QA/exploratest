"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Accessibility (serious): Elements must meet minimum color contrast ratio thresholds
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-35b66cd0',
    title='Accessibility (serious): Elements must meet minimum color contrast ratio thresholds',
    target='parabank',
    oracle='accessibility',
    rule='color-contrast',
    severity='sev-medium',
    start='/parabank/overview.htm',
    charter='bank-accessibility',
    run='20261223-140621-7068',
    found_at='2026-12-23T14:18:16+00:00',
)


@pytest.mark.bug(fingerprint="fp-35b66cd0", severity="sev-medium", oracle="accessibility", target="parabank", around="The steps done twice in a row")
def test_fp_35b66cd0_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.get_by_role("link", name="home", exact=True).click()
        page.get_by_role("link", name="New! Online Bill Pay", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.locator("a >> nth=2").click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("button", name="Open New Account", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.goto(BUG.start)
        page.get_by_role("link", name="home", exact=True).click()
        page.get_by_role("link", name="New! Online Bill Pay", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.locator("a >> nth=2").click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("button", name="Open New Account", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()


@pytest.mark.bug(fingerprint="fp-35b66cd0", severity="sev-medium", oracle="accessibility", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_35b66cd0_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.get_by_role("link", name="home", exact=True).click()
        page.get_by_role("link", name="New! Online Bill Pay", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.locator("a >> nth=2").click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("button", name="Open New Account", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-35b66cd0", severity="sev-medium", oracle="accessibility", target="parabank", around="The same steps with every check watching")
def test_fp_35b66cd0_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.get_by_role("link", name="home", exact=True).click()
        page.get_by_role("link", name="New! Online Bill Pay", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.locator("a >> nth=2").click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.get_by_role("link", name="Open New Account", exact=True).click()
        page.get_by_role("button", name="Open New Account", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
