"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Server error 503 on GET /checkout
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-c6ed047c',
    title='Server error 503 on GET /checkout',
    target='shopify-store',
    oracle='http-5xx',
    rule='GET 503',
    severity='sev-high',
    start='/checkout',
    charter='error-recovery',
    run='20261222-040531-2b1b',
    found_at='2026-12-22T04:42:18+00:00',
)


@pytest.mark.bug(fingerprint="fp-c6ed047c", severity="sev-high", oracle="http-5xx", target="shopify-store", around="Refresh, then go back, after the steps")
def test_fp_c6ed047c_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-c6ed047c", severity="sev-high", oracle="http-5xx", target="shopify-store", around="The same steps with every check watching")
def test_fp_c6ed047c_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all"):
        pass  # the page as it loads
