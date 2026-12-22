"""The agent is not trapped by a dialog over the page, by something blocking its clicks, or by a link that leaves the target."""

from __future__ import annotations

import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from exploratest import browser_agent
from exploratest.browser import launch_browser
from exploratest.browser_agent import execute, observe
from exploratest.config import load_catalog, load_profile, plan_charters
from exploratest.deciders import DecideInput
from exploratest.models import Action, Click, Goto
from exploratest.session import SessionResult, run_session

ROOT = Path(__file__).resolve().parents[2]
SHOP = """<!doctype html><html lang="en"><title>Shop</title><main><h1>Shop</h1>
<a href="/catalog">Catalog</a> <a href="/leave">Log in</a>
<details><summary>Search</summary><form><input aria-label="Search terms"><button>Go</button></form></details>
<button onclick="document.querySelector('#%s').style.display='block'">Cart</button></main>
<div id="cover" style="display:none;position:fixed;inset:0;background:#0008"></div>
<div id="drawer" style="display:none"><div style="position:fixed;inset:0;background:#0008"></div>
<div role="dialog" aria-modal="true" aria-label="Your cart" style="position:fixed;right:0;top:0;width:300px;height:100%%;background:#fff">
<button onclick="document.querySelector('#drawer').style.display='none'">Close</button><a href="/checkout">Check out</a></div></div></html>"""


class Handler(BaseHTTPRequestHandler):
    opens = "drawer"

    def do_GET(self) -> None:
        if self.path == "/leave" and "127.0.0.1" in self.headers["Host"]:  # as a store's Log in link goes to the platform's site
            self.send_response(302)
            self.send_header("Location", f"http://localhost:{self.server.server_address[1]}/elsewhere")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write((SHOP % self.opens).encode())

    def log_message(self, *args: object) -> None: ...


@pytest.fixture
def shop(request: pytest.FixtureRequest) -> Iterator[str]:
    handler = type("H", (Handler,), {"opens": getattr(request, "param", "drawer")})
    server = ThreadingHTTPServer(("0.0.0.0", 0), handler)  # noqa: S104 - reached as 127.0.0.1 and as localhost
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


class Clicks:
    """Clicks the elements named, in turn, then keeps clicking the last one."""

    name = "scripted"

    def __init__(self, *names: str) -> None:
        self.names = list(names)

    def decide(self, input: DecideInput) -> Action:
        name = self.names.pop(0) if len(self.names) > 1 else self.names[0]
        ref = next((e.ref for e in input.observation.elements if e.name == name), 999)
        return Click(ref=ref, reason=f"click {name}")


def explore(shop: str, out: Path, decider: Clicks, steps: int) -> SessionResult:
    profile = load_profile("demo-shop", ROOT, {"EXPLORATEST_BASE_URL": shop})
    profile = profile.model_copy(update={"allowed_hosts": ["127.0.0.1"], "state": {}, "oracles": ["page-errors"]})
    catalog, _ = load_catalog(ROOT)
    charter = plan_charters(catalog, profile, "short", ["landmark-navigation"])[0]
    charter = charter.model_copy(update={"max_steps": steps, "start_paths": ["/"], "oracles": ["page-errors"]})
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        try:
            return run_session(browser=browser, profile=profile, charter=charter, decider=decider, inputs=[], out_dir=out, env={})
        finally:
            browser.close()


def test_only_the_open_dialog_can_be_used_while_it_covers_the_page(shop: str) -> None:
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        page = browser.new_page()
        page.goto(shop)

        def names() -> list[str]:
            return [e.name for e in observe(page).elements]

        assert names() == ["Catalog", "Log in", "Cart"]  # a closed dialog hides nothing; a closed panel's fields cannot be used
        for click, then in [("Cart", ["Close", "Check out"]), ("Close", ["Catalog", "Log in", "Cart"])]:
            seen = observe(page)
            ref = next(e.ref for e in seen.elements if e.name == click)
            assert execute(page, Click(ref=ref, reason=""), seen, 1).ok
            assert names() == then
        browser.close()


@pytest.mark.parametrize("shop", ["cover"], indirect=True)
def test_reloads_the_page_when_something_blocks_every_click(shop: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(browser_agent, "ACTION_TIMEOUT", 500)
    # the cover opens, two clicks fail, the page is loaded again, and the next click works
    session = explore(shop, tmp_path, Clicks("Cart", "Catalog"), steps=5)
    assert [s.ok for s in session.steps] == [True, False, False, True, True]
    assert isinstance(session.steps[3].action, Goto) and "blocked" in session.steps[3].action.reason
    assert session.status == "completed"
    # a page that never recovers still ends as stuck, not as an endless loop of reloads
    stuck = explore(shop, tmp_path / "stuck", Clicks("Missing"), steps=40)
    assert stuck.status == "stuck" and sum(isinstance(s.action, Goto) for s in stuck.steps) == 3


def test_returns_to_the_target_when_a_link_leaves_it(shop: str, tmp_path: Path) -> None:
    session = explore(shop, tmp_path, Clicks("Log in", "Catalog"), steps=3)
    left, back, after = session.steps
    assert left.url_after.startswith("http://localhost")
    assert isinstance(back.action, Goto) and "outside the target" in back.action.reason and back.url_after == f"{shop}/"
    assert after.ok and after.url_after == f"{shop}/catalog" and session.status == "completed"


@pytest.mark.parametrize(
    ("style", "status"),
    [
        ("position:absolute;top:-9999px;visibility:hidden;opacity:0", "ok"),  # parked by hCaptcha on every page with a form
        ("position:absolute;top:-9999px", "ok"),
        ("position:fixed;top:20px;left:20px", "blocked-captcha"),
        ("display:block;margin-top:3000px", "blocked-captcha"),  # further down the page, but shown
    ],
)
def test_only_a_captcha_that_is_shown_blocks_the_session(shop: str, style: str, status: str) -> None:
    with sync_playwright() as pw:
        browser = launch_browser(pw)
        page = browser.new_page()
        page.goto(shop)
        page.evaluate(
            """style => { const f = document.createElement('iframe'); f.src = '/captcha'; f.width = 300; f.height = 150;
            const d = document.createElement('div'); d.style.cssText = style; d.append(f); document.body.append(d); }""",
            style,
        )
        assert observe(page).status == status
        browser.close()
