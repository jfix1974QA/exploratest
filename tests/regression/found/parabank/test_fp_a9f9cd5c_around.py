"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Accessibility (critical): Images must have alternative text
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-a9f9cd5c',
    title='Accessibility (critical): Images must have alternative text',
    target='parabank',
    oracle='accessibility',
    rule='image-alt',
    severity='sev-high',
    start='/parabank/overview.htm',
    charter='bank-accessibility',
    run='20261223-083537-ea08',
    found_at='2026-12-23T08:40:11+00:00',
)


@pytest.mark.bug(fingerprint="fp-a9f9cd5c", severity="sev-high", oracle="accessibility", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_a9f9cd5c_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-a9f9cd5c", severity="sev-high", oracle="accessibility", target="parabank", around="The same steps with every check watching")
def test_fp_a9f9cd5c_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all"):
        pass  # the page as it loads
