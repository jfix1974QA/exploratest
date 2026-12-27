"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Cart maths: Cart is empty but total is -10.00
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-7eaae27b',
    title='Cart maths: Cart is empty but total is -10.00',
    target='demo-shop',
    oracle='cart-math',
    rule='empty-cart-total-zero',
    severity='sev-high',
    start='/products/linen-apron',
    charter='discount-lifecycle',
    run='20261223-140018-2b55',
    found_at='2026-12-23T14:05:29+00:00',
)


@pytest.mark.bug(fingerprint="fp-7eaae27b", severity="sev-high", oracle="cart-math", target="demo-shop", around="Neighbouring value \"-1\" in \"Quantity for Linen Apron\" instead of \"0\"")
def test_fp_7eaae27b_around_value_1() -> None:
    with around_replay(BUG, "Neighbouring value \"-1\" in \"Quantity for Linen Apron\" instead of \"0\"", watch="bug") as page:
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()
        page.goto("/products/linen-apron")
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("0")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.locator("form >> nth=1 >> input[name=\"email\"]").fill("INVALID")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("navigation", name="Footer", exact=True).get_by_role("link", name="Shipping", exact=True).click()
        page.goto("/products/linen-apron")
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Linen Apron", exact=True).fill("-1")
        page.get_by_role("main").get_by_role("button", name="Update Linen Apron", exact=True).click()


@pytest.mark.bug(fingerprint="fp-7eaae27b", severity="sev-high", oracle="cart-math", target="demo-shop", around="Neighbouring value \"1\" in \"Quantity for Linen Apron\" instead of \"0\"")
def test_fp_7eaae27b_around_value_2() -> None:
    with around_replay(BUG, "Neighbouring value \"1\" in \"Quantity for Linen Apron\" instead of \"0\"", watch="bug") as page:
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()
        page.goto("/products/linen-apron")
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("0")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.locator("form >> nth=1 >> input[name=\"email\"]").fill("INVALID")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("navigation", name="Footer", exact=True).get_by_role("link", name="Shipping", exact=True).click()
        page.goto("/products/linen-apron")
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Linen Apron", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Update Linen Apron", exact=True).click()


@pytest.mark.bug(fingerprint="fp-7eaae27b", severity="sev-high", oracle="cart-math", target="demo-shop", around="Neighbouring value \"100\" in \"Quantity for Linen Apron\" instead of \"0\"")
def test_fp_7eaae27b_around_value_3() -> None:
    with around_replay(BUG, "Neighbouring value \"100\" in \"Quantity for Linen Apron\" instead of \"0\"", watch="bug") as page:
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()
        page.goto("/products/linen-apron")
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("0")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.locator("form >> nth=1 >> input[name=\"email\"]").fill("INVALID")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("navigation", name="Footer", exact=True).get_by_role("link", name="Shipping", exact=True).click()
        page.goto("/products/linen-apron")
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Linen Apron", exact=True).fill("100")
        page.get_by_role("main").get_by_role("button", name="Update Linen Apron", exact=True).click()


@pytest.mark.bug(fingerprint="fp-7eaae27b", severity="sev-high", oracle="cart-math", target="demo-shop", around="The steps done twice in a row")
def test_fp_7eaae27b_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()
        page.goto("/products/linen-apron")
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("0")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.locator("form >> nth=1 >> input[name=\"email\"]").fill("INVALID")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("navigation", name="Footer", exact=True).get_by_role("link", name="Shipping", exact=True).click()
        page.goto("/products/linen-apron")
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Linen Apron", exact=True).fill("0")
        page.get_by_role("main").get_by_role("button", name="Update Linen Apron", exact=True).click()
        page.goto(BUG.start)
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()
        page.goto("/products/linen-apron")
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("0")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.locator("form >> nth=1 >> input[name=\"email\"]").fill("INVALID")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("navigation", name="Footer", exact=True).get_by_role("link", name="Shipping", exact=True).click()
        page.goto("/products/linen-apron")
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Linen Apron", exact=True).fill("0")
        page.get_by_role("main").get_by_role("button", name="Update Linen Apron", exact=True).click()


@pytest.mark.bug(fingerprint="fp-7eaae27b", severity="sev-high", oracle="cart-math", target="demo-shop", around="Refresh, then go back, after the steps")
def test_fp_7eaae27b_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()
        page.goto("/products/linen-apron")
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("0")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.locator("form >> nth=1 >> input[name=\"email\"]").fill("INVALID")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("navigation", name="Footer", exact=True).get_by_role("link", name="Shipping", exact=True).click()
        page.goto("/products/linen-apron")
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Linen Apron", exact=True).fill("0")
        page.get_by_role("main").get_by_role("button", name="Update Linen Apron", exact=True).click()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-7eaae27b", severity="sev-high", oracle="cart-math", target="demo-shop", around="The same steps with every check watching")
def test_fp_7eaae27b_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="About", exact=True).click()
        page.goto("/products/linen-apron")
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("0")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("navigation", name="Main", exact=True).get_by_role("link", name="Cart", exact=True).click()
        page.locator("form >> nth=1 >> input[name=\"email\"]").fill("INVALID")
        page.get_by_role("contentinfo").get_by_role("button", name="Subscribe", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("navigation", name="Footer", exact=True).get_by_role("link", name="Shipping", exact=True).click()
        page.goto("/products/linen-apron")
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True).fill("1")
        page.get_by_role("main").get_by_role("button", name="Add to cart", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("textbox", name="Discount code", exact=True).fill("SAVE10")
        page.get_by_role("main").get_by_role("button", name="Apply", exact=True).click()
        page.get_by_role("main").get_by_role("spinbutton", name="Quantity for Linen Apron", exact=True).fill("0")
        page.get_by_role("main").get_by_role("button", name="Update Linen Apron", exact=True).click()
