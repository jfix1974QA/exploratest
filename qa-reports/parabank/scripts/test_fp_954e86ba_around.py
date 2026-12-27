"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Accessibility (critical): Form elements must have labels
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-954e86ba',
    title='Accessibility (critical): Form elements must have labels',
    target='parabank',
    oracle='accessibility',
    rule='label',
    severity='sev-high',
    start='/parabank/overview.htm',
    charter='bank-accessibility',
    run='20261226-160007-b657',
    found_at='2026-12-26T16:08:58+00:00',
)


@pytest.mark.bug(fingerprint="fp-954e86ba", severity="sev-high", oracle="accessibility", target="parabank", around="The steps done twice in a row")
def test_fp_954e86ba_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.get_by_role("link", name="12567", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.get_by_role("link", name="contact", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.locator("a >> nth=26").click()
        page.goto(BUG.start)
        page.get_by_role("link", name="12567", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.get_by_role("link", name="contact", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.locator("a >> nth=26").click()


@pytest.mark.bug(fingerprint="fp-954e86ba", severity="sev-high", oracle="accessibility", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_954e86ba_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.get_by_role("link", name="12567", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.get_by_role("link", name="contact", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.locator("a >> nth=26").click()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-954e86ba", severity="sev-high", oracle="accessibility", target="parabank", around="The same steps with every check watching")
def test_fp_954e86ba_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.get_by_role("link", name="12567", exact=True).click()
        page.get_by_role("link", name="Find Transactions", exact=True).click()
        page.get_by_role("link", name="contact", exact=True).click()
        page.get_by_role("link", name="Site Map", exact=True).click()
        page.locator("a >> nth=26").click()
