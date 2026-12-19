"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Accessibility (critical): Form elements must have labels
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-59cf6203',
    title='Accessibility (critical): Form elements must have labels',
    target='demo-shop',
    oracle='accessibility',
    rule='label',
    severity='sev-high',
    start='/',
    charter='accessibility-sweep',
    run='demo-explore-3',
    found_at='2026-12-19T12:56:11+00:00',
)


@pytest.mark.bug(fingerprint="fp-59cf6203", severity="sev-high", oracle="accessibility", target="demo-shop", around="Refresh, then go back, after the steps")
def test_fp_59cf6203_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-59cf6203", severity="sev-high", oracle="accessibility", target="demo-shop", around="The same steps with every check watching")
def test_fp_59cf6203_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        pass  # the page as it loads
