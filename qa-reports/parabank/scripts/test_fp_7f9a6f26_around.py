"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Accessibility (critical): Form elements must have labels
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-7f9a6f26',
    title='Accessibility (critical): Form elements must have labels',
    target='parabank',
    oracle='accessibility',
    rule='label',
    severity='sev-high',
    start='/parabank/overview.htm',
    charter='bank-accessibility',
    run='20261225-160012-eb69',
    found_at='2026-12-25T16:07:47+00:00',
)


@pytest.mark.bug(fingerprint="fp-7f9a6f26", severity="sev-high", oracle="accessibility", target="parabank", around="The steps done twice in a row")
def test_fp_7f9a6f26_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.get_by_role("link", name="12567", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.goto(BUG.start)
        page.get_by_role("link", name="12567", exact=True).click()
        page.goto("/parabank/billpay.htm")


@pytest.mark.bug(fingerprint="fp-7f9a6f26", severity="sev-high", oracle="accessibility", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_7f9a6f26_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.get_by_role("link", name="12567", exact=True).click()
        page.goto("/parabank/billpay.htm")
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-7f9a6f26", severity="sev-high", oracle="accessibility", target="parabank", around="The same steps with every check watching")
def test_fp_7f9a6f26_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.get_by_role("link", name="12567", exact=True).click()
        page.goto("/parabank/billpay.htm")
