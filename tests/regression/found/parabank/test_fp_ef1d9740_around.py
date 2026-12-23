"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: FI06: Transfer of "0" was carried out: 2 line(s) were added to the history
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
    fingerprint='fp-ef1d9740',
    title='FI06: Transfer of "0" was carried out: 2 line(s) were added to the history',
    target='parabank',
    oracle='ledger',
    rule='zero-moves-nothing',
    severity='sev-medium',
    start='/parabank/overview.htm',
    charter='bank-balance-integrity',
    run='20261223-083537-ea08',
    found_at='2026-12-23T08:40:11+00:00',
)


@pytest.mark.bug(fingerprint="fp-ef1d9740", severity="sev-medium", oracle="ledger", target="parabank", around="Neighbouring value \"-1\" in \"the field\" instead of \"0\"")
def test_fp_ef1d9740_around_value_1() -> None:
    with around_replay(BUG, "Neighbouring value \"-1\" in \"the field\" instead of \"0\"", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.locator("#amount").fill("-1")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()


@pytest.mark.bug(fingerprint="fp-ef1d9740", severity="sev-medium", oracle="ledger", target="parabank", around="Neighbouring value \"1\" in \"the field\" instead of \"0\"")
def test_fp_ef1d9740_around_value_2() -> None:
    with around_replay(BUG, "Neighbouring value \"1\" in \"the field\" instead of \"0\"", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.locator("#amount").fill("1")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()


@pytest.mark.bug(fingerprint="fp-ef1d9740", severity="sev-medium", oracle="ledger", target="parabank", around="Neighbouring value \"100\" in \"the field\" instead of \"0\"")
def test_fp_ef1d9740_around_value_3() -> None:
    with around_replay(BUG, "Neighbouring value \"100\" in \"the field\" instead of \"0\"", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.locator("#amount").fill("100")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()


@pytest.mark.bug(fingerprint="fp-ef1d9740", severity="sev-medium", oracle="ledger", target="parabank", around="The steps done twice in a row")
def test_fp_ef1d9740_around_repeated() -> None:
    with around_replay(BUG, "The steps done twice in a row", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.locator("#amount").fill("0")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.goto(BUG.start)
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.locator("#amount").fill("0")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()


@pytest.mark.bug(fingerprint="fp-ef1d9740", severity="sev-medium", oracle="ledger", target="parabank", around="Refresh, then go back, after the steps")
def test_fp_ef1d9740_around_refresh_and_back() -> None:
    with around_replay(BUG, "Refresh, then go back, after the steps", watch="bug") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.locator("#amount").fill("0")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.reload()
        page.go_back()


@pytest.mark.bug(fingerprint="fp-ef1d9740", severity="sev-medium", oracle="ledger", target="parabank", around="The same steps with every check watching")
def test_fp_ef1d9740_around_every_check() -> None:
    with around_replay(BUG, "The same steps with every check watching", watch="all") as page:
        page.get_by_role("link", name="Transfer Funds", exact=True).click()
        page.locator("#amount").fill("10")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
        page.locator("a >> nth=3").click()
        page.get_by_role("link", name="Bill Pay", exact=True).click()
        page.goto("/parabank/transfer.htm")
        page.locator("#amount").fill("0")
        page.locator("#toAccountId").select_option(label="54321")
        page.get_by_role("button", name="Transfer", exact=True).click()
