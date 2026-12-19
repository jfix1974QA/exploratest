"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Broken link: /shipping returns 404
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-b69492be',
    title='Broken link: /shipping returns 404',
    target='demo-shop',
    oracle='broken-links',
    rule='404',
    severity='sev-medium',
    start='/',
    charter='landmark-navigation',
    run='demo-explore-2',
    found_at='2026-12-19T13:43:37+00:00',
)


@pytest.mark.bug(fingerprint="fp-b69492be", severity="sev-medium", oracle="broken-links", target="demo-shop", around="The steps done twice in a row")
def test_fp_b69492be_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()
        page.get_by_role("navigation", name="Footer", exact=True).get_by_role("link", name="Shipping", exact=True).click()
        page.goto(BUG.start)
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()
        page.get_by_role("navigation", name="Footer", exact=True).get_by_role("link", name="Shipping", exact=True).click()


@pytest.mark.bug(fingerprint="fp-b69492be", severity="sev-medium", oracle="broken-links", target="demo-shop", around="Refresh, then go back, after the steps")
def test_fp_b69492be_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()
        page.get_by_role("navigation", name="Footer", exact=True).get_by_role("link", name="Shipping", exact=True).click()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-b69492be", severity="sev-medium", oracle="broken-links", target="demo-shop", around="The same steps with every check watching")
def test_fp_b69492be_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()
        page.get_by_role("navigation", name="Footer", exact=True).get_by_role("link", name="Shipping", exact=True).click()
