"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Accessibility (serious): Elements must meet minimum color contrast ratio thresholds
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-145da22e',
    title='Accessibility (serious): Elements must meet minimum color contrast ratio thresholds',
    target='parabank',
    oracle='accessibility',
    rule='color-contrast',
    severity='sev-medium',
    start='/parabank/overview.htm',
    charter='bank-accessibility',
    run='20261227-040017-0b96',
    found_at='2026-12-27T04:09:19+00:00',
)


@pytest.mark.bug(fingerprint="fp-145da22e", severity="sev-medium", oracle="accessibility", target="parabank", around="The steps done twice in a row")
def test_fp_145da22e_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.get_by_role("link", name="12789", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="about", exact=True).click()
        page.locator("a >> nth=3").click()
        page.goto("/parabank/overview.htm")
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="home", exact=True).click()
        page.goto(BUG.start)
        page.get_by_role("link", name="12789", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="about", exact=True).click()
        page.locator("a >> nth=3").click()
        page.goto("/parabank/overview.htm")
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="home", exact=True).click()


@pytest.mark.bug(fingerprint="fp-145da22e", severity="sev-medium", oracle="accessibility", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_145da22e_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.get_by_role("link", name="12789", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="about", exact=True).click()
        page.locator("a >> nth=3").click()
        page.goto("/parabank/overview.htm")
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="home", exact=True).click()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-145da22e", severity="sev-medium", oracle="accessibility", target="parabank", around="The same steps with every check watching")
def test_fp_145da22e_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.get_by_role("link", name="12789", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.get_by_role("link", name="about", exact=True).click()
        page.locator("a >> nth=3").click()
        page.goto("/parabank/overview.htm")
        page.get_by_role("link", name="Contact Us", exact=True).click()
        page.get_by_role("link", name="Request Loan", exact=True).click()
        page.get_by_role("link", name="home", exact=True).click()
