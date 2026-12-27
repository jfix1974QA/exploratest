"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: Overdrawn: Transfer of $10.00 was accepted from account 12345, which held -$2419.10
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-447d5fb3',
    title='Overdrawn: Transfer of $10.00 was accepted from account 12345, which held -$2419.10',
    target='parabank',
    oracle='ledger',
    rule='within-balance',
    severity='sev-high',
    start='/parabank/overview.htm',
    charter='bank-balance-integrity',
    run='20261223-083537-ea08',
    found_at='2026-12-23T08:40:11+00:00',
)


@pytest.mark.bug(fingerprint="fp-447d5fb3", severity="sev-high", oracle="ledger", target="parabank", around="Neighbouring value \"9\" in \"the field\" instead of \"10\"")
def test_fp_447d5fb3_around_value_1() -> None:
    with around_replay(BUG, "Neighbouring value \"9\" in \"the field\" instead of \"10\"", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("9")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()


@pytest.mark.bug(fingerprint="fp-447d5fb3", severity="sev-high", oracle="ledger", target="parabank", around="Neighbouring value \"11\" in \"the field\" instead of \"10\"")
def test_fp_447d5fb3_around_value_2() -> None:
    with around_replay(BUG, "Neighbouring value \"11\" in \"the field\" instead of \"10\"", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("11")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()


@pytest.mark.bug(fingerprint="fp-447d5fb3", severity="sev-high", oracle="ledger", target="parabank", around="Neighbouring value \"0\" in \"the field\" instead of \"10\"")
def test_fp_447d5fb3_around_value_3() -> None:
    with around_replay(BUG, "Neighbouring value \"0\" in \"the field\" instead of \"10\"", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("0")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()


@pytest.mark.bug(fingerprint="fp-447d5fb3", severity="sev-high", oracle="ledger", target="parabank", around="Neighbouring value \"-1\" in \"the field\" instead of \"10\"")
def test_fp_447d5fb3_around_value_4() -> None:
    with around_replay(BUG, "Neighbouring value \"-1\" in \"the field\" instead of \"10\"", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("-1")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()


@pytest.mark.bug(fingerprint="fp-447d5fb3", severity="sev-high", oracle="ledger", target="parabank", around="The steps done twice in a row")
def test_fp_447d5fb3_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.goto(BUG.start)
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()


@pytest.mark.bug(fingerprint="fp-447d5fb3", severity="sev-high", oracle="ledger", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_447d5fb3_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-447d5fb3", severity="sev-high", oracle="ledger", target="parabank", around="The same steps with every check watching")
def test_fp_447d5fb3_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
