"""The financial invariants in a real browser, against a small bank with its own books, ParaBank's addresses and one planted bug at a time."""

from __future__ import annotations

import itertools
import json
import math
import os
import re
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from exploratest.models import Detection, fingerprint_of
from exploratest.regression import run_regression
from exploratest.reports import describe_step
from exploratest.run import RunResult, run_exploration

ROOT = Path(__file__).resolve().parents[2]
USER, SECRET = "bank-tester", "made-up-Pass-word-1"
API = "/parabank/services_proxy/bank/"
SCRIPT = """<script>
const say = (t) => { document.querySelector('#say').textContent = t };
const load = () => fetch('services_proxy/bank/customers/7/accounts').then((r) => r.json()).then((rows) => {
  document.querySelectorAll('select').forEach((s) => { s.innerHTML = rows.map((a) => `<option>${a.id}</option>`).join('') });
  const table = document.querySelector('tbody');
  if (table) table.innerHTML = rows.map((a) => `<tr><td>${a.id}</td><td>$${a.balance.toFixed(2)}</td></tr>`).join('');
});
load();
const send = (url, done) => fetch('services_proxy/bank/' + url, { method: 'POST' }).then((r) => say(r.ok ? done : 'Please enter a valid amount.'));
</script>"""
PAGES = {
    "overview": '<h1>Accounts Overview</h1><table id="accountTable"><thead><tr><th>Account</th><th>Balance</th></tr></thead><tbody></tbody></table>',
    "transfer": """<h1>Transfer Funds</h1><form onsubmit="send(`transfer?fromAccountId=${f.value}&toAccountId=${t.value}&amount=${amount.value}`, 'Transfer Complete!'); return false">
<label>Amount <input id="amount" name="amount"></label> <label>From <select id="f"></select></label> <label>To <select id="t"></select></label>
<input type="submit" value="Transfer"></form>""",
    "billpay": """<h1>Bill Payment Service</h1><form onsubmit="send(`billpay?accountId=${f.value}&amount=${amount.value}`, 'Bill Payment Complete'); return false">
<label>Amount <input id="amount" name="amount"></label> <label>From <select id="f"></select></label><input type="submit" value="Send Payment"></form>""",
}
MENU = '<a href="overview.htm">Accounts Overview</a> <a href="transfer.htm">Transfer Funds</a> <a href="billpay.htm">Bill Pay</a>'
LOGIN = '<form action="login.htm" method="POST"><input name="username"><input type="password" name="password"><input type="submit" value="Log In"></form>'


class Bank(ThreadingHTTPServer):
    bug = ""
    resets = 0
    moved: set[str]  # accounts that money moved in or out of, kept when the data is reset

    def open(self) -> None:
        self.lock, self.ids = threading.Lock(), itertools.count(1)
        self.balances = {"501": 100_000, "502": 50_000, "503": 20_000}
        self.lines: dict[str, list[dict]] = {a: [] for a in self.balances}
        self.sent: set[str] = set()

    def book(self, account: str, kind: str, amount: int) -> None:
        self.moved.add(account)
        self.lines[account].append({"id": next(self.ids), "accountId": int(account), "type": kind, "amount": amount / 100})

    def move(self, kind: str, source: str, target: str | None, typed: str) -> int:
        """Moves money as a correct bank would, apart from the planted bug. Returns the HTTP status."""
        with self.lock:
            number = float(typed) * 100 if re.fullmatch(r"-?\d{1,9}(\.\d{1,3})?", typed) else math.nan
            whole = not math.isnan(number) and abs(number - round(number)) < 1e-6
            allowed = whole and 0 < number <= self.balances[source]
            allowed |= self.bug == "records-zero" and number == 0
            allowed |= self.bug == "takes-negatives" and whole and number < 0
            allowed |= self.bug == "overdraws" and whole and number > 0
            allowed |= self.bug == "rounds-unevenly" and 0 < number <= self.balances[source]
            if not allowed:
                if self.bug == "failure-takes-money":
                    self.balances[source] -= 100
                return 400
            amount, credited = (round(number), round(number)) if whole else (math.floor(number), math.ceil(number))
            again = f"{kind} {source} {target} {typed}"
            if again in self.sent and self.bug != "duplicates":
                return 409  # a second click on the same form; opening the form again allows it
            self.sent.add(again)
            self.balances[source] -= amount
            self.book(source, "Debit", amount)
            if target:
                if self.bug == "wrong-account":
                    target = "502" if target != "502" else "503"
                self.balances[target] += credited - (1 if self.bug == "loses-a-cent" else 0)
                if self.bug != "missing-history":
                    self.book(target, "Credit", credited)
            return 200


class Handler(BaseHTTPRequestHandler):
    server: Bank

    def reply(self, body: str, status: int = 200, kind: str = "text/html", **headers: str) -> None:
        self.send_response(status)
        for k, v in {"Content-Type": kind, "Content-Length": str(len(body.encode())), **headers}.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        self.wfile.write(body.encode())

    def handle_page(self) -> None:
        url, bank = urlsplit(self.path), self.server
        form = parse_qs(self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode())
        page = url.path.removeprefix("/parabank/").removesuffix(".htm")
        if page == "login" and form.get("password") == [SECRET]:
            return self.reply("", 302, Location="overview.htm", Set_Cookie="JSESSIONID=signed-in; HttpOnly")
        if self.command == "POST" and page == "services/bank/initializeDB":
            bank.resets += 1
            bank.open()
            return self.reply("", 204)
        if page == "favicon.ico" or url.path == "/favicon.ico":
            return self.reply("", 204)
        if "signed-in" not in self.headers.get("Cookie", ""):
            return self.reply(f'<!doctype html><html lang="en"><title>Bank</title><main>{LOGIN}</main></html>')
        if url.path.startswith(API):
            return self.api(url.path.removeprefix(API), {k: v[0] for k, v in parse_qs(url.query).items()})
        bank.sent.clear()
        if bank.bug == "drifts" and page == "overview" and any(bank.lines.values()):
            bank.balances["502"] += 1  # a balance that changes with nothing in the history to explain it
        script = SCRIPT.replace("a.balance.toFixed", "(a.balance - 1).toFixed") if bank.bug == "stale-page" else SCRIPT
        self.reply(
            f'<!doctype html><html lang="en"><title>Bank</title><main>{PAGES.get(page, "")}<p id="say"></p></main>{script}<footer>{MENU}</footer></html>'
        )

    def api(self, path: str, q: dict[str, str]) -> None:
        bank = self.server
        if self.command == "POST":
            status = bank.move(path, q.get("fromAccountId") or q["accountId"], q.get("toAccountId"), q.get("amount", ""))
            return self.reply("{}", status, "application/json")
        if path == "customers/7/accounts":
            rows = [{"id": int(a), "customerId": 7, "type": "CHECKING", "balance": b / 100} for a, b in bank.balances.items()]
            return self.reply(json.dumps(rows), kind="application/json")
        self.reply(json.dumps(bank.lines[path.split("/")[1]]), kind="application/json")

    do_GET = do_POST = handle_page

    def log_message(self, *args: object) -> None: ...


@pytest.fixture(scope="module")
def bank() -> Iterator[Bank]:
    server = Bank(("127.0.0.1", 0), Handler)
    server.moved = set()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def explore(bank: Bank, tmp_path: Path, bug: str, *charters: str) -> RunResult:
    bank.bug, bank.moved = bug, set()
    bank.open()
    env = {k: v for k, v in os.environ.items() if k not in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY")}
    env |= {"PARABANK_BASE_URL": f"http://127.0.0.1:{bank.server_address[1]}", "PARABANK_USERNAME": USER, "PARABANK_PASSWORD": SECRET}
    env |= {"EXPLORATEST_DB": str(tmp_path / "h.db"), "EXPLORATEST_REGRESSION_DIR": str(tmp_path / "pack")}
    return run_exploration(
        target="parabank", mode="short", charters=list(charters), decider="heuristic", seed=3, out_dir=tmp_path / "run", root=ROOT, env=env,
        log=lambda *_: None,
    )  # fmt: skip


def broken(result: RunResult) -> set[str]:
    return {f.rule for f in result.findings if f.oracle == "ledger"}


def test_a_correct_bank_breaks_no_invariant(bank: Bank, tmp_path: Path) -> None:
    result = explore(bank, tmp_path, "", "bank-transfer-boundaries", "bank-repeated-payments", "bank-multiple-reconciliation")
    assert all(s.status == "completed" for s in result.sessions) and broken(result) == set()
    assert {"501", "503"} <= bank.moved  # money really moved, between two different accounts
    steps = [s for session in result.sessions for s in session.steps]
    assert any(".select_option(label=" in s.code and s.ok for s in steps)
    double = next(s for s in steps if s.code.endswith(".dblclick()"))
    assert double.ok and describe_step(double.to_json()).startswith("Double-click")


@pytest.mark.parametrize(
    ("bug", "charter", "rule"),
    [
        ("loses-a-cent", "bank-transfer-boundaries", "debits-equal-credits"),
        ("failure-takes-money", "bank-transfer-boundaries", "failed-moves-nothing"),
        ("missing-history", "bank-transfer-boundaries", "completed-in-history"),
        ("duplicates", "bank-repeated-payments", "no-duplicates"),
        ("drifts", "bank-balance-integrity", "balances-reconcile"),
        ("records-zero", "bank-transfer-boundaries", "zero-moves-nothing"),
        ("takes-negatives", "bank-transfer-boundaries", "negative-is-rejected"),
        ("stale-page", "bank-balance-integrity", "same-on-every-page"),
        ("wrong-account", "bank-transfer-boundaries", "right-accounts"),
        ("rounds-unevenly", "bank-decimal-precision", "precision-kept"),
        ("overdraws", "bank-available-balance", "within-balance"),
    ],
)
def test_each_planted_money_bug_is_found_by_its_invariant(bank: Bank, tmp_path: Path, bug: str, charter: str, rule: str) -> None:
    result = explore(bank, tmp_path, bug, charter)
    assert broken(result) == {rule}
    finding = next(f for f in result.findings if f.rule == rule)
    assert finding.deterministic and finding.business_rule and "Balances before and after the step" in finding.detail
    assert finding.state and "; 502 $" in finding.state.data["accounts"]
    test = next(t for t in result.regression_tests if t.fingerprint == finding.fingerprint)
    assert (tmp_path / "pack" / test.file).is_file()


REPLAY = """
import pytest
from exploratest.regression_runtime import Bug, around_replay, bug_replay

BUG = Bug(fingerprint={fp!r}, title="Transfer of 0", target="parabank", oracle="ledger", rule="zero-moves-nothing", severity="sev-medium",
          start="/parabank/transfer.htm", charter="bank-balance-integrity")


def transfer(page, amount):
    page.locator("#amount").fill(amount)
    page.locator("#t").select_option(label="502")
    page.get_by_role("button", name="Transfer", exact=True).click()


@pytest.mark.bug(fingerprint={fp!r}, severity="sev-medium", oracle="ledger", target="parabank")
def test_bug():
    with bug_replay(BUG) as page:
        transfer(page, "10")
        transfer(page, "0")
        transfer(page, "20")  # a later transfer must not hide the one of zero


@pytest.mark.bug(fingerprint={fp!r}, severity="sev-medium", oracle="ledger", target="parabank", around="then a step that is not there")
def test_around():
    with around_replay(BUG, "then a step that is not there") as page:
        transfer(page, "0")
        page.locator("#not-there").click()
"""


def test_a_replay_checks_after_every_step_on_fresh_data(bank: Bank, tmp_path: Path) -> None:
    fp = fingerprint_of(Detection(oracle="ledger", rule="zero-moves-nothing", severity="sev-medium", title="t", detail="d",
                                  url="http://127.0.0.1/parabank/transfer.htm"))  # fmt: skip
    file = tmp_path / "pack" / "found" / "parabank" / "test_zero.py"
    file.parent.mkdir(parents=True)
    file.write_text(REPLAY.format(fp=fp), encoding="utf-8")
    env = {**os.environ, "PARABANK_BASE_URL": f"http://127.0.0.1:{bank.server_address[1]}", "PARABANK_USERNAME": USER}
    env |= {"PARABANK_PASSWORD": SECRET, "EXPLORATEST_DB": str(tmp_path / "h.db"), "EXPLORATEST_REGRESSION_DIR": str(tmp_path / "pack")}
    ids = [f"found/parabank/test_zero.py::{name}" for name in ("test_bug", "test_around")]
    outcomes = {}
    for bug in ("records-zero", ""):
        bank.bug, bank.resets = bug, 0
        bank.open()
        bank.balances["501"] = 0  # left empty by an earlier test: nothing could be transferred without a reset
        result = run_regression(ids=ids, out_dir=tmp_path / f"out-{bug}", root=ROOT, env=env, log=lambda _: None)
        outcomes[bug] = [t.outcome for t in result.tests]
        assert bank.resets == 2
        assert any(e["amount"] == 0 for e in bank.lines["501"]) == (bug == "records-zero")
    # with the bug both fail, even though the last step of the second is not on the page; without it, that step skips the test
    assert outcomes == {"records-zero": ["failed", "failed"], "": ["passed", "skipped"]}
