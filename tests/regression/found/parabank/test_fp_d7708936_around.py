"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Server error 500 on GET /parabank/activity.htm
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-d7708936',
    title='Server error 500 on GET /parabank/activity.htm',
    target='parabank',
    oracle='http-5xx',
    rule='GET 500',
    severity='sev-high',
    start='/parabank/overview.htm',
    charter='bank-balance-integrity',
    run='20261223-140621-7068',
    found_at='2026-12-23T14:18:16+00:00',
)


@pytest.mark.bug(fingerprint="fp-d7708936", severity="sev-high", oracle="http-5xx", target="parabank", around="Neighbouring value \"10.99\" in \"the field\" instead of \"10.999\"")
def test_fp_d7708936_around_value_1() -> None:
    with around_replay(BUG, "Neighbouring value \"10.99\" in \"the field\" instead of \"10.999\"", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10.99")
        page.locator("#fromAccountId").select_option(label="13122")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.goto("/parabank/activity.htm?id=13122")


@pytest.mark.bug(fingerprint="fp-d7708936", severity="sev-high", oracle="http-5xx", target="parabank", around="Neighbouring value \"11.01\" in \"the field\" instead of \"10.999\"")
def test_fp_d7708936_around_value_2() -> None:
    with around_replay(BUG, "Neighbouring value \"11.01\" in \"the field\" instead of \"10.999\"", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("11.01")
        page.locator("#fromAccountId").select_option(label="13122")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.goto("/parabank/activity.htm?id=13122")


@pytest.mark.bug(fingerprint="fp-d7708936", severity="sev-high", oracle="http-5xx", target="parabank", around="Neighbouring value \"0\" in \"the field\" instead of \"10.999\"")
def test_fp_d7708936_around_value_3() -> None:
    with around_replay(BUG, "Neighbouring value \"0\" in \"the field\" instead of \"10.999\"", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("0")
        page.locator("#fromAccountId").select_option(label="13122")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.goto("/parabank/activity.htm?id=13122")


@pytest.mark.bug(fingerprint="fp-d7708936", severity="sev-high", oracle="http-5xx", target="parabank", around="Neighbouring value \"-0.01\" in \"the field\" instead of \"10.999\"")
def test_fp_d7708936_around_value_4() -> None:
    with around_replay(BUG, "Neighbouring value \"-0.01\" in \"the field\" instead of \"10.999\"", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("-0.01")
        page.locator("#fromAccountId").select_option(label="13122")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.goto("/parabank/activity.htm?id=13122")


@pytest.mark.bug(fingerprint="fp-d7708936", severity="sev-high", oracle="http-5xx", target="parabank", around="The steps done twice in a row")
def test_fp_d7708936_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10.999")
        page.locator("#fromAccountId").select_option(label="13122")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.goto("/parabank/activity.htm?id=13122")
        page.goto(BUG.start)
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10.999")
        page.locator("#fromAccountId").select_option(label="13122")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.goto("/parabank/activity.htm?id=13122")


@pytest.mark.bug(fingerprint="fp-d7708936", severity="sev-high", oracle="http-5xx", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_d7708936_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10.999")
        page.locator("#fromAccountId").select_option(label="13122")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.goto("/parabank/activity.htm?id=13122")
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-d7708936", severity="sev-high", oracle="http-5xx", target="parabank", around="The same steps with every check watching")
def test_fp_d7708936_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10.999")
        page.locator("#fromAccountId").select_option(label="13122")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.get_by_role("link", name="Accounts Overview", exact=True).click()
        page.goto("/parabank/activity.htm?id=13122")
