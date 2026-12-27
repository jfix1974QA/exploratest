"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Accessibility (serious): Elements must meet minimum color contrast ratio thresholds
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-7599008a',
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


@pytest.mark.bug(fingerprint="fp-7599008a", severity="sev-medium", oracle="accessibility", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_7599008a_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-7599008a", severity="sev-medium", oracle="accessibility", target="parabank", around="The same steps with every check watching")
def test_fp_7599008a_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all"):
        pass  # the page as it loads
