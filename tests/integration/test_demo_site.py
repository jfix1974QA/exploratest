"""The public, read-only demo: every page works from a plain folder of files, and nothing in it can be changed."""

import contextlib
import functools
import http.server
import re
import subprocess
import sys
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
CLAUDE_RUN = "20261227-120533-9b57"
REGRESSION_RUN = "20261227-123618-e048"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_args: object) -> None: ...


@pytest.fixture(scope="module")
def site(tmp_path_factory: pytest.TempPathFactory) -> Iterator[tuple[Path, str]]:
    base = tmp_path_factory.mktemp("pages")
    subprocess.run([sys.executable, ROOT / "scripts" / "build_demo.py", "build", "--out", base / "exploratest"], check=True)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(base)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield base / "exploratest", f"http://127.0.0.1:{server.server_port}/exploratest/"  # in a folder, as on GitHub Pages
    server.shutdown()


@pytest.fixture(scope="module")
def page(site: tuple[Path, str]) -> Iterator[Page]:
    with sync_playwright() as p, contextlib.closing(p.chromium.launch()) as browser:
        page = browser.new_page()
        page.set_default_timeout(15_000)
        problems: list[str] = []
        page.on("pageerror", lambda e: problems.append(str(e)))
        page.on("response", lambda r: problems.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        yield page
        assert problems == []


def test_every_page_opens_and_every_button_is_off(site: tuple[Path, str], page: Page) -> None:
    _, url = site
    for route, heading in [("new", "Start an exploration run"), ("regression", "Regression pack"), ("schedules", "Schedules"),
                           ("schedules/new", "Add a schedule"), ("runs", "Runs")]:  # fmt: skip
        page.goto(f"{url}index.html#/{route}")
        page.reload()
        page.get_by_role("heading", level=1, name=heading).wait_for()
        page.wait_for_load_state("networkidle")
        assert page.locator("main [role=alert]:visible").count() == 0, route
        assert page.locator("main button:enabled").count() == 0, route
        assert page.get_by_text("Read-only demo.", exact=True).is_visible()


def test_all_targets_show_their_tests_with_parabank_first(site: tuple[Path, str], page: Page) -> None:
    page.goto(f"{site[1]}index.html#/new")
    page.reload()
    targets = page.locator("input[name=target]")
    page.locator("#target-parabank").wait_for()
    assert [targets.nth(i).get_attribute("value") for i in range(3)] == ["parabank", "demo-shop", "shopify-store"]
    for target in ("demo-shop", "shopify-store", "parabank"):
        page.locator(f"#target-{target}").check()
        page.locator("#charters-all").wait_for()
        assert page.get_by_text("Could not load").count() == 0


def test_runs_open_with_their_evidence(site: tuple[Path, str], page: Page) -> None:
    page.goto(f"{site[1]}index.html#/runs")
    page.reload()
    page.locator("tbody a").first.wait_for()
    links = [a.get_attribute("href") for a in page.locator("tbody a").all()]
    assert f"#/runs/{CLAUDE_RUN}" in links and f"#/runs/{REGRESSION_RUN}" in links
    for link in links:
        page.goto(f"{site[1]}index.html{link}")
        page.get_by_role("heading", level=1, name=(link or "").split("/")[-1]).wait_for()
        page.wait_for_function("document.querySelector('.log')?.textContent.length > 50")
    page.goto(f"{site[1]}index.html#/runs/{CLAUDE_RUN}/finding/fp-5bff4dfb")
    picture = page.locator("#fp-5bff4dfb img")
    picture.scroll_into_view_if_needed()
    page.wait_for_function("document.querySelector('#fp-5bff4dfb img').naturalWidth > 0")
    assert page.locator("#run-explored-by").inner_text() == "Claude"


def test_nothing_can_be_changed(site: tuple[Path, str], page: Page) -> None:
    page.goto(f"{site[1]}index.html")
    status = page.evaluate("fetch('api/runs', { method: 'POST', body: '{}' }).then((r) => r.status)")
    assert status == 403


def test_every_link_leads_to_a_file(site: tuple[Path, str]) -> None:
    folder, _ = site
    missing = []
    for f in folder.rglob("*.html"):
        for link in re.findall(r'(?:href|src|srcset)="([^"#]+)', f.read_text(encoding="utf-8")):
            if not re.match(r"[a-z]+:", link) and not (f.parent / link).exists():
                missing.append(f"{f.relative_to(folder)}: {link}")
    assert missing == []


def test_no_recordings_or_private_folders_are_published(site: tuple[Path, str]) -> None:
    folder, _ = site
    assert [f for f in folder.rglob("*") if f.name in ("trace.zip", "network.har")] == []
    text = "".join(f.read_text(encoding="utf-8") for f in (folder / "api").rglob("*.json"))
    assert "trace.zip" not in text and "network.har" not in text and not re.search(r"Users[\\/]+\w", text)
