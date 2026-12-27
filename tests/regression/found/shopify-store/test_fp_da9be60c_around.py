"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Console error: Suppressed error while exporting metrics: TypeError: Failed to fetch     at http
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-da9be60c',
    title='Console error: Suppressed error while exporting metrics: TypeError: Failed to fetch     at http',
    target='shopify-store',
    oracle='console-errors',
    rule='Suppressed error while exporting metrics: TypeError: Failed to fetch',
    severity='sev-low',
    start='/',
    charter='error-recovery',
    run='20261219-164054-55f4',
    found_at='2026-12-19T16:57:47+00:00',
)


@pytest.mark.bug(fingerprint="fp-da9be60c", severity="sev-low", oracle="console-errors", target="shopify-store", around="The steps done twice in a row")
def test_fp_da9be60c_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.get_by_role("main").get_by_role("link", name="Hydrogen", exact=True).click()
        # step 2 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
        # step 3 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.get_by_role("main").get_by_role("link", name="The Collection Snowboard: Oxygen", exact=True).click()
        page.goto(BUG.start)
        page.get_by_role("main").get_by_role("link", name="Hydrogen", exact=True).click()
        # step 2 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
        # step 3 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.get_by_role("main").get_by_role("link", name="The Collection Snowboard: Oxygen", exact=True).click()


@pytest.mark.bug(fingerprint="fp-da9be60c", severity="sev-low", oracle="console-errors", target="shopify-store", around="Refresh, then go back, after the steps")
def test_fp_da9be60c_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.get_by_role("main").get_by_role("link", name="Hydrogen", exact=True).click()
        # step 2 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
        # step 3 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.get_by_role("main").get_by_role("link", name="The Collection Snowboard: Oxygen", exact=True).click()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-da9be60c", severity="sev-low", oracle="console-errors", target="shopify-store", around="The same steps with every check watching")
def test_fp_da9be60c_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.get_by_role("main").get_by_role("link", name="Hydrogen", exact=True).click()
        # step 2 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
        # step 3 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.get_by_role("main").get_by_role("link", name="The Collection Snowboard: Oxygen", exact=True).click()
