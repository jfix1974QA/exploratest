"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Server error 500 on POST /cart/update
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-6d537183',
    title='Server error 500 on POST /cart/update',
    target='demo-shop',
    oracle='http-5xx',
    rule='POST 500',
    severity='sev-high',
    start='/products/canvas-tote',
    charter='cart-quantity-boundaries',
    run='20261222-140010-7873',
    found_at='2026-12-22T14:21:51+00:00',
)


@pytest.mark.bug(fingerprint="fp-6d537183", severity="sev-high", oracle="http-5xx", target="demo-shop", around="Neighbouring value \"98\" in \"Quantity for Canvas Tote\" instead of \"99\"")
def test_fp_6d537183_around_value_1() -> None:
    with around_replay(BUG, "Neighbouring value \"98\" in \"Quantity for Canvas Tote\" instead of \"99\"", watch="bug") as page:
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("11")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Canvas Tote", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Update Canvas Tote", exact=True).click()
        page.locator("form >> nth=2 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("01")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.goto("/cart")
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Home", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("10")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Canvas Tote", exact=True).fill("98")
        page.get_by_role("main").get_by_role("button", name="Update Canvas Tote", exact=True).click()


@pytest.mark.bug(fingerprint="fp-6d537183", severity="sev-high", oracle="http-5xx", target="demo-shop", around="Neighbouring value \"100\" in \"Quantity for Canvas Tote\" instead of \"99\"")
def test_fp_6d537183_around_value_2() -> None:
    with around_replay(BUG, "Neighbouring value \"100\" in \"Quantity for Canvas Tote\" instead of \"99\"", watch="bug") as page:
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("11")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Canvas Tote", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Update Canvas Tote", exact=True).click()
        page.locator("form >> nth=2 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("01")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.goto("/cart")
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Home", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("10")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Canvas Tote", exact=True).fill("100")
        page.get_by_role("main").get_by_role("button", name="Update Canvas Tote", exact=True).click()


@pytest.mark.bug(fingerprint="fp-6d537183", severity="sev-high", oracle="http-5xx", target="demo-shop", around="Neighbouring value \"0\" in \"Quantity for Canvas Tote\" instead of \"99\"")
def test_fp_6d537183_around_value_3() -> None:
    with around_replay(BUG, "Neighbouring value \"0\" in \"Quantity for Canvas Tote\" instead of \"99\"", watch="bug") as page:
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("11")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Canvas Tote", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Update Canvas Tote", exact=True).click()
        page.locator("form >> nth=2 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("01")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.goto("/cart")
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Home", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("10")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Canvas Tote", exact=True).fill("0")
        page.get_by_role("main").get_by_role("button", name="Update Canvas Tote", exact=True).click()


@pytest.mark.bug(fingerprint="fp-6d537183", severity="sev-high", oracle="http-5xx", target="demo-shop", around="Neighbouring value \"-1\" in \"Quantity for Canvas Tote\" instead of \"99\"")
def test_fp_6d537183_around_value_4() -> None:
    with around_replay(BUG, "Neighbouring value \"-1\" in \"Quantity for Canvas Tote\" instead of \"99\"", watch="bug") as page:
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("11")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Canvas Tote", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Update Canvas Tote", exact=True).click()
        page.locator("form >> nth=2 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("01")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.goto("/cart")
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Home", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("10")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Canvas Tote", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Update Canvas Tote", exact=True).click()


@pytest.mark.bug(fingerprint="fp-6d537183", severity="sev-high", oracle="http-5xx", target="demo-shop", around="The steps done twice in a row")
def test_fp_6d537183_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("11")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Canvas Tote", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Update Canvas Tote", exact=True).click()
        page.locator("form >> nth=2 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("01")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.goto("/cart")
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Home", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("10")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Canvas Tote", exact=True).fill("99")
        page.get_by_role("main").get_by_role("button", name="Update Canvas Tote", exact=True).click()
        page.goto(BUG.start)
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("11")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Canvas Tote", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Update Canvas Tote", exact=True).click()
        page.locator("form >> nth=2 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("01")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.goto("/cart")
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Home", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("10")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Canvas Tote", exact=True).fill("99")
        page.get_by_role("main").get_by_role("button", name="Update Canvas Tote", exact=True).click()


@pytest.mark.bug(fingerprint="fp-6d537183", severity="sev-high", oracle="http-5xx", target="demo-shop", around="Refresh, then go back, after the steps")
def test_fp_6d537183_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("11")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Canvas Tote", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Update Canvas Tote", exact=True).click()
        page.locator("form >> nth=2 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("01")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.goto("/cart")
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Home", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("10")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Canvas Tote", exact=True).fill("99")
        page.get_by_role("main").get_by_role("button", name="Update Canvas Tote", exact=True).click()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-6d537183", severity="sev-high", oracle="http-5xx", target="demo-shop", around="The same steps with every check watching")
def test_fp_6d537183_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("11")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Canvas Tote", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Update Canvas Tote", exact=True).click()
        page.locator("form >> nth=2 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("01")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.goto("/cart")
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Home", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("10")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.locator("form >> nth=0 >> input[name=\"email\"]").fill("buyer@example.test")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Canvas Tote", exact=True).fill("99")
        page.get_by_role("main").get_by_role("button", name="Update Canvas Tote", exact=True).click()
