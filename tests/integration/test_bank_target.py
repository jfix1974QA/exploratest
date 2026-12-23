"""The ParaBank target against a small bank with its layout and three planted bugs: signing in, pages ruled out, and money checks."""

from __future__ import annotations

import json
import os
import re
import threading
import zipfile
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from urllib.parse import parse_qs, quote_plus

import pytest
from playwright.sync_api import sync_playwright

from exploratest.browser import launch_browser
from exploratest.browser_agent import AuthError, authenticate, observe, path_blocker, sign_in
from exploratest.config import load_profile
from exploratest.reports import compact_exploration
from exploratest.run import RunResult, run_exploration

ROOT = Path(__file__).resolve().parents[2]
USER, SECRET = "bank-tester", "made-up/Pass word+1"  # only this file's bank knows them
ACCOUNTS = {"13344": 51550, "13455": 10000}
LOGIN = '<form action="login.htm{sid}" method="POST"><input name="username"><input type="password" name="password"><input type="submit" value="Log In"></form>'
MENU = "".join(
    f'<li><a href="{page}.htm{{sid}}">{name}</a></li>'
    for page, name in [("overview", "Accounts Overview"), ("transfer", "Transfer Funds"), ("billpay", "Bill Pay"), ("logout", "Log Out"),
                       ("admin", "Admin Page"), ("updateprofile", "Update Contact Info"), ("services", "Services")]
)  # fmt: skip
OVERVIEW = """<h1>Accounts Overview</h1><table id="accountTable"><thead><tr><th>Account</th><th>Balance*</th><th>Available Amount</th></tr></thead>
<tbody></tbody></table><script>setTimeout(() => fetch('services_proxy/accounts').then(r => r.json()).then(rows => {
document.querySelector('tbody').innerHTML = rows.map(([n, b]) => `<tr><td>${n}</td><td>${b}</td><td>${b}</td></tr>`).join('') }), 50)</script>"""
SEND = """<div id="done"></div><script>function send() { const v = document.querySelector('[name$=amount]').value;
if (!/^-?[0-9.]+$/.test(v)) { document.querySelector('#done').textContent = 'Please enter a valid amount.'; return }
document.querySelector('#done').textContent = `%s` }</script>"""
TRANSFER = (
    '<h1>Transfer Funds</h1><form onsubmit="send(); return false">Amount: $<input id="amount" name="amount"><input type="submit" value="Transfer"></form>'
    + (SEND % "$${v} has been transferred from account #13344 to account #13455.")
)
BILLPAY = (
    '<h1>Bill Payment Service</h1><form>Payee <input name="payee.name"> Account <input name="payee.accountNumber"> Amount <input name="amount">'
    '<input type="button" value="Send Payment" onclick="send()"></form>'
    + SEND
    % "Bill Payment to Test in the amount of $${v} from account 13344 was successful."
)
PAGES = {"overview": OVERVIEW, "transfer": TRANSFER, "billpay": BILLPAY, "requestloan": "<h1>Loan</h1>", "services": "<h1>Services</h1>"}


class Bank(ThreadingHTTPServer):
    requests: list[str]
    expired = False


class Handler(BaseHTTPRequestHandler):
    server: Bank

    def reply(self, body: str, status: int = 200, headers: dict[str, str] | None = None, kind: str = "text/html") -> None:
        self.send_response(status)
        for k, v in {"Content-Type": kind, "Content-Length": str(len(body.encode())), **(headers or {})}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body.encode())

    def handle_page(self) -> None:
        path = self.path.split("?")[0].split(";")[0]
        self.server.requests.append(f"{self.command} {path}")
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        cookie = self.headers.get("Cookie", "")
        sid = "" if "JSESSIONID" in cookie else ";jsessionid=ABC"  # in every link until the browser returns the cookie, as Tomcat does
        page = path.removeprefix("/parabank/").removesuffix(".htm")
        if page == "login":
            form = {k: v[0] for k, v in parse_qs(body).items()}
            if form.get("username") == USER and form.get("password") == SECRET:
                self.reply("", 302, {"Location": "overview.htm", "Set-Cookie": "JSESSIONID=signed-in; HttpOnly"})
                return
            self.reply("<h1>Error!</h1><p>The username and password could not be verified.</p>" + LOGIN.format(sid=sid))
        elif path in ("/favicon.ico", "/parabank/services/bank/initializeDB"):
            self.reply("", 204)
        elif "signed-in" not in cookie or self.server.expired or page not in {*PAGES, "services_proxy/accounts"}:
            self.reply(f'<!doctype html><html lang="en"><title>Bank</title><main>{LOGIN.format(sid=sid)}</main></html>')
        elif page == "services_proxy/accounts":
            rows = [[n, f"${b / 100:,.2f}"] for n, b in ACCOUNTS.items()]
            self.reply(json.dumps([*rows, ["Total", "$600.00"]]), kind="application/json")  # planted: the accounts add up to 615.50
        else:
            self.reply(
                f'<!doctype html><html lang="en"><title>Bank</title><main>{PAGES[page]}</main><footer><ul>{MENU.format(sid=sid)}</ul></footer></html>'
            )

    do_GET = do_POST = handle_page

    def log_message(self, *args: object) -> None: ...


@pytest.fixture
def bank() -> Iterator[Bank]:
    server = Bank(("127.0.0.1", 0), Handler)
    server.requests = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def env_for(bank: Bank, **extra: str) -> dict[str, str]:
    url = f"http://127.0.0.1:{bank.server_address[1]}"
    env = {k: v for k, v in os.environ.items() if k not in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY")}
    return {**env, "PARABANK_BASE_URL": url, "PARABANK_USERNAME": USER, "PARABANK_PASSWORD": SECRET, **extra}


def explore(bank: Bank, tmp_path: Path, *charters: str) -> RunResult:
    env = env_for(bank, EXPLORATEST_DB=str(tmp_path / "h.db"), EXPLORATEST_REGRESSION_DIR=str(tmp_path / "pack"))
    return run_exploration(
        target="parabank", mode="short", charters=list(charters), decider="heuristic", seed=2, out_dir=tmp_path / "run", root=ROOT, env=env,
        log=lambda *_: None,
    )  # fmt: skip


def test_explores_the_bank_and_finds_the_money_bugs_without_recording_the_sign_in(bank: Bank, tmp_path: Path) -> None:
    result = explore(bank, tmp_path, "bank-transfer-boundaries", "bank-bill-payment-inputs", "bank-page-tour", "bank-balance-integrity")
    assert [s.status for s in result.sessions] == ["completed"] * 4
    titles = " | ".join(f.title for f in result.findings)
    assert "Total 600.00 ≠ sum of the accounts 615.50" in titles
    assert re.search(r"Transfer of \$(0|-\S+) was accepted", titles)
    paid = [s for s in result.sessions[1].steps if "Send Payment" in s.code]
    assert paid and all(s.ok for s in paid)  # the payment form, which only a script sends, was filled in and sent

    # pages that would affect other people, or end the session, are never requested, though every page links to them
    asked = {r.split("/")[-1] for r in bank.requests}
    assert {"overview.htm", "transfer.htm", "billpay.htm"} <= asked
    assert not asked & {"admin.htm", "logout.htm", "updateprofile.htm", "register.htm", "lookup.htm"}

    # the password is in no evidence file: not the trace, the network log, the session log or the results
    secrets = [s.encode() for s in (SECRET, quote_plus(SECRET), json.dumps(SECRET)[1:-1])]
    files = [f for f in tmp_path.rglob("*") if f.is_file()]
    assert sum(f.name == "trace.zip" for f in files) == 4
    for f in files:
        parts = [zipfile.ZipFile(f).read(n) for n in zipfile.ZipFile(f).namelist()] if f.suffix == ".zip" else [f.read_bytes()]
        assert not any(s in p for s in secrets for p in parts), f"{f.name} holds the password"
    assert not any("jsessionid" in s.url_after for session in result.sessions for s in session.steps)


class ScriptedClaude:
    """Fills in the amount, sends the form, and suspects a problem that no automatic check looks for. No request leaves the computer."""

    def __init__(self) -> None:
        self.prompts: list[str] = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kwargs: Any) -> Any:
        prompt = kwargs["messages"][0]["content"]
        self.prompts.append(kwargs["system"][0]["text"] + prompt)
        if "Plan the next step." in prompt:
            field, send = re.search(r'\[(\d+)\] textbox "amount"([^\n]*)', prompt), re.search(r'\[(\d+)\] button "Transfer"', prompt)
            action: dict[str, Any] = {
                "type": "goto",
                "ref": None,
                "value": None,
                "path": "/parabank/transfer.htm",
                "reason": "r",
                "expected": "e",
            }
            if field and send:
                filled = 'value="25"' in field[2]
                action |= {"type": "click", "ref": int(send[1])} if filled else {"type": "fill", "ref": int(field[1]), "value": "25"}
                action["path"] = None
            reply: dict[str, Any] = {
                "opportunity": "Transfer money",
                "hypothesis": "The balances may not change",
                "test_id": "TRF-05",
                "action": action,
            }
        else:
            sent = "has been transferred" in prompt
            bug = {"title": "Balances do not change", "severity": "sev-high", "detail": "Same as before.", "business_rule": "both-sides"}
            reply = {"verdict": "unexpected" if sent else "unclear", "actual": "Balances are the same." if sent else "Not sent yet.", "reason": "r",
                     "hypothesis": "confirmed" if sent else "unclear", "pack_test": "not-met" if sent else "not-tested", "bug": bug if sent else None}  # fmt: skip
        usage = SimpleNamespace(input_tokens=1, cache_creation_input_tokens=0, cache_read_input_tokens=0, output_tokens=1)
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=json.dumps(reply))], stop_reason="end_turn", usage=usage)


def test_claude_states_hypotheses_and_compares_the_bank_with_the_test_pack(bank: Bank, tmp_path: Path) -> None:
    claude, lines = ScriptedClaude(), []
    env = env_for(bank, EXPLORATEST_DB=str(tmp_path / "h.db"), EXPLORATEST_REGRESSION_DIR=str(tmp_path / "pack"))
    result = run_exploration(
        target="parabank", mode="short", charters=["bank-transfer-boundaries"], decider="llm", seed=2, out_dir=tmp_path / "run", root=ROOT, env=env,
        log=lines.append, client=claude,
    )  # fmt: skip
    [session] = result.sessions
    assert result.decider == "claude" and session.status == "completed"
    assert any(s.hypothesis and s.hypothesis.test_id == "TRF-05" for s in session.steps)
    [bug] = [f for f in result.findings if f.oracle == "ai-judge"]
    assert not bug.deterministic and bug.business_rule and "takes the same amount" in bug.business_rule
    report = (tmp_path / "run" / str(bug.candidate)).read_text(encoding="utf-8")
    assert "| **Hypothesis** | The balances may not change |" in report and "| **Test pack** | TRF-05" in report
    assert not any(t.fingerprint == bug.fingerprint for t in result.regression_tests)  # a person confirms it first
    [compared] = compact_exploration(json.loads((tmp_path / "run" / "run.json").read_text(encoding="utf-8")))["sessions"][0]["hypotheses"]
    assert (compared["result"], compared["packTest"]) == ("confirmed", "not-met")
    assert any("💡 Hypothesis [TRF-05]" in line for line in lines) and any("requests" in line and "tokens" in line for line in lines)
    assert not any(secret in p for p in claude.prompts for secret in (SECRET, "signed-in", "jsessionid"))


def test_a_session_that_is_signed_out_is_an_error_not_a_pass(bank: Bank, tmp_path: Path) -> None:
    class Expires(list[str]):
        def append(self, item: str) -> None:
            super().append(item)
            bank.expired = bank.expired or sum("transfer.htm" in r for r in self) > 0

    bank.requests = Expires()
    [session] = explore(bank, tmp_path, "bank-page-tour").sessions
    assert session.status == "error" and "asking to sign in again" in session.stop_reason


def test_sign_in_problems_are_explained(bank: Bank) -> None:
    profile = load_profile("parabank", ROOT, env_for(bank))
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        with pytest.raises(AuthError, match="PARABANK_USERNAME and PARABANK_PASSWORD"):
            sign_in(browser.new_context(), profile, {})
        with pytest.raises(AuthError, match="were not accepted"):
            authenticate(browser.new_page(), profile, env_for(bank, PARABANK_PASSWORD="wrong"))
        # links to the pages ruled out are not offered to the agent
        context = browser.new_context()
        sign_in(context, profile, env_for(bank))
        page = context.new_page()
        page.goto(f"{profile.base_url}/parabank/billpay.htm")
        seen = observe(page, path_blocker(profile.blocked_paths))
        assert [e.name for e in seen.elements if e.role == "link"] == ["Accounts Overview", "Transfer Funds", "Bill Pay", "Services"]
        # fields without an accessible name are described, and a form sent by script can be submitted
        assert [e.name for e in seen.elements if e.role == "textbox"] == ["payee name", "payee account number", "amount"]
        assert [e.name for e in seen.elements if e.submits] == ["Send Payment"]
        browser.close()
