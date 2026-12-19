"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Uncaught TypeError: Cannot read properties of undefined (reading 'render')
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-09d9869d',
    title="Uncaught TypeError: Cannot read properties of undefined (reading 'render')",
    target='demo-shop',
    oracle='page-errors',
    rule='TypeError: Cannot read properties of undefined (reading "")',
    severity='sev-medium',
    start='/products/linen-apron',
    charter='discount-lifecycle',
    run='demo-explore-1',
    found_at='2026-12-19T16:20:11+00:00',
)


@pytest.mark.bug(fingerprint="fp-09d9869d", severity="sev-medium", oracle="page-errors", target="demo-shop", around="Neighbouring value \"10\" in \"Quantity\" instead of \"11\"")
def test_fp_09d9869d_around_value_1() -> None:
    with around_replay(BUG, "Neighbouring value \"10\" in \"Quantity\" instead of \"11\"", watch="bug") as page:
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("10")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()


@pytest.mark.bug(fingerprint="fp-09d9869d", severity="sev-medium", oracle="page-errors", target="demo-shop", around="Neighbouring value \"12\" in \"Quantity\" instead of \"11\"")
def test_fp_09d9869d_around_value_2() -> None:
    with around_replay(BUG, "Neighbouring value \"12\" in \"Quantity\" instead of \"11\"", watch="bug") as page:
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("12")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()


@pytest.mark.bug(fingerprint="fp-09d9869d", severity="sev-medium", oracle="page-errors", target="demo-shop", around="Neighbouring value \"0\" in \"Quantity\" instead of \"11\"")
def test_fp_09d9869d_around_value_3() -> None:
    with around_replay(BUG, "Neighbouring value \"0\" in \"Quantity\" instead of \"11\"", watch="bug") as page:
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("0")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()


@pytest.mark.bug(fingerprint="fp-09d9869d", severity="sev-medium", oracle="page-errors", target="demo-shop", around="Neighbouring value \"-1\" in \"Quantity\" instead of \"11\"")
def test_fp_09d9869d_around_value_4() -> None:
    with around_replay(BUG, "Neighbouring value \"-1\" in \"Quantity\" instead of \"11\"", watch="bug") as page:
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()


@pytest.mark.bug(fingerprint="fp-09d9869d", severity="sev-medium", oracle="page-errors", target="demo-shop", around="The steps done twice in a row")
def test_fp_09d9869d_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("11")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()
        page.goto(BUG.start)
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("11")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()


@pytest.mark.bug(fingerprint="fp-09d9869d", severity="sev-medium", oracle="page-errors", target="demo-shop", around="Refresh, then go back, after the steps")
def test_fp_09d9869d_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("11")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-09d9869d", severity="sev-medium", oracle="page-errors", target="demo-shop", around="The same steps with every check watching")
def test_fp_09d9869d_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("11")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()
