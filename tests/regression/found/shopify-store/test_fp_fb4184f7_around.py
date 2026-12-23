"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Console error: Error producing monorail event MonorailRequestError: Error completing request. A
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-fb4184f7',
    title='Console error: Error producing monorail event MonorailRequestError: Error completing request. A',
    target='shopify-store',
    oracle='console-errors',
    rule='Error producing monorail event MonorailRequestError: Error completing request. A network failure may have prevented the ',
    severity='sev-low',
    start='/products/canvas-tote',
    charter='cart-quantity-boundaries',
    run='20261219-164054-55f4',
    found_at='2026-12-19T16:57:47+00:00',
)


@pytest.mark.bug(fingerprint="fp-fb4184f7", severity="sev-low", oracle="console-errors", target="shopify-store", around="The steps done twice in a row")
def test_fp_fb4184f7_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.goto("/cart")
        page.get_by_role("main").get_by_role("link", name="Continue shopping", exact=True).click()
        # step 3 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("Test")
        # step 4 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        # step 5 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("999999")
        # step 6 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.goto("/cart")
        # step 8 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("Test")
        # step 9 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        # step 10 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("99")
        # step 11 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.goto("/products/canvas-tote")
        # step 13 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("100")
        # step 14 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.goto("/products/canvas-tote")
        # step 16 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("99")
        # step 17 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.goto("/cart")
        # step 19 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("Test")
        # step 20 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.get_by_role("main").get_by_role("link", name="Log in", exact=True).click()
        # step 22 failed during exploration (Page.goto: net::ERR_BLOCKED_BY_CLIENT at https://shopify.com/cart): page.goto("/cart")
        page.goto(BUG.start)
        page.goto("/cart")
        page.get_by_role("main").get_by_role("link", name="Continue shopping", exact=True).click()
        # step 3 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("Test")
        # step 4 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        # step 5 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("999999")
        # step 6 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.goto("/cart")
        # step 8 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("Test")
        # step 9 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        # step 10 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("99")
        # step 11 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.goto("/products/canvas-tote")
        # step 13 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("100")
        # step 14 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.goto("/products/canvas-tote")
        # step 16 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("99")
        # step 17 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.goto("/cart")
        # step 19 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("Test")
        # step 20 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.get_by_role("main").get_by_role("link", name="Log in", exact=True).click()
        # step 22 failed during exploration (Page.goto: net::ERR_BLOCKED_BY_CLIENT at https://shopify.com/cart): page.goto("/cart")


@pytest.mark.bug(fingerprint="fp-fb4184f7", severity="sev-low", oracle="console-errors", target="shopify-store", around="Refresh, then go back, after the steps")
def test_fp_fb4184f7_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.goto("/cart")
        page.get_by_role("main").get_by_role("link", name="Continue shopping", exact=True).click()
        # step 3 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("Test")
        # step 4 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        # step 5 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("999999")
        # step 6 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.goto("/cart")
        # step 8 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("Test")
        # step 9 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        # step 10 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("99")
        # step 11 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.goto("/products/canvas-tote")
        # step 13 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("100")
        # step 14 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.goto("/products/canvas-tote")
        # step 16 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("99")
        # step 17 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.goto("/cart")
        # step 19 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("Test")
        # step 20 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.get_by_role("main").get_by_role("link", name="Log in", exact=True).click()
        # step 22 failed during exploration (Page.goto: net::ERR_BLOCKED_BY_CLIENT at https://shopify.com/cart): page.goto("/cart")
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-fb4184f7", severity="sev-low", oracle="console-errors", target="shopify-store", around="The same steps with every check watching")
def test_fp_fb4184f7_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.goto("/cart")
        page.get_by_role("main").get_by_role("link", name="Continue shopping", exact=True).click()
        # step 3 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("Test")
        # step 4 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        # step 5 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("999999")
        # step 6 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.goto("/cart")
        # step 8 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("Test")
        # step 9 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        # step 10 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("99")
        # step 11 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.goto("/products/canvas-tote")
        # step 13 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("100")
        # step 14 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.goto("/products/canvas-tote")
        # step 16 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("99")
        # step 17 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.goto("/cart")
        # step 19 failed during exploration (Locator.fill: Timeout 5000ms exceeded.): page.locator("#Search-In-Modal").fill("Test")
        # step 20 failed during exploration (Locator.click: Timeout 5000ms exceeded.): page.get_by_role("banner").get_by_role("button", name="Search", exact=True).click()
        page.get_by_role("main").get_by_role("link", name="Log in", exact=True).click()
        # step 22 failed during exploration (Page.goto: net::ERR_BLOCKED_BY_CLIENT at https://shopify.com/cart): page.goto("/cart")
