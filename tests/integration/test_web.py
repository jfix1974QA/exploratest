"""The web app: API safety, WCAG 2.2 AA accessibility, keyboard use, and the regression pack in the browser."""

import json
import re
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from playwright.sync_api import Browser, Page, expect, sync_playwright

from exploratest.config import CATEGORIES, ConfigError, load_profile
from exploratest.oracles import run_axe
from exploratest.web.server import RunningApp, start_web_app

ROOT = Path(__file__).resolve().parents[2]
SCREENSHOTS = ROOT / "docs" / "screenshots"
RUN_URL = re.compile(r"#/runs/\d{8}-\d{6}-[0-9a-f]{4}$")

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def app(tmp_path_factory: pytest.TempPathFactory) -> Iterator[RunningApp]:
    base = tmp_path_factory.mktemp("web")
    # Bugs found during these tests become regression tests in a scratch pack and history, never in the repository.
    env = {"DEMO_SHOP_BUGS": "on", "EXPLORATEST_REGRESSION_DIR": str(base / "pack"), "EXPLORATEST_DB": str(base / "history.db")}
    running = start_web_app(port=0, root=ROOT, runs_dir=base / "runs", env=env)
    yield running
    running.close()


@pytest.fixture(scope="module")
def browser() -> Iterator[Browser]:
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        yield b
        b.close()


@pytest.fixture(scope="module")
def state() -> SimpleNamespace:
    return SimpleNamespace(finished_run_id="")


def wait_for_idle(app: RunningApp, seconds: int = 180) -> None:
    deadline = time.time() + seconds
    while not app.is_idle() and time.time() < deadline:
        time.sleep(0.2)
    assert app.is_idle()


def request(app: RunningApp, path: str, body: Any = None, headers: dict[str, str] | None = None) -> tuple[int, dict[str, str], Any]:
    data = json.dumps(body).encode() if body is not None else None
    hdrs = {"content-type": "application/json"} if headers is None else headers
    req = urllib.request.Request(app.url + path, data=data, headers=hdrs if data else {}, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as res:  # noqa: S310 - local test server
            raw, status, h = res.read(), res.status, dict(res.headers)
    except urllib.error.HTTPError as err:
        raw, status, h = err.read(), err.code, dict(err.headers)
    try:
        return status, {k.lower(): v for k, v in h.items()}, json.loads(raw)
    except ValueError:
        return status, {k.lower(): v for k, v in h.items()}, raw


def expect_accessible(page: Page, label: str) -> None:
    """Every WCAG 2.2 AA violation found by axe fails the test, with a readable list."""
    violations = run_axe(page)
    assert [f"{label}: {v['id']} ({v['impact']}) {', '.join(' '.join(n['target']) for n in v['nodes'])}" for v in violations] == []


# ---------- API ----------


def test_serves_the_app_with_strict_security_headers(app: RunningApp) -> None:
    status, headers, _ = request(app, "/")
    assert status == 200
    assert "script-src 'self'" in headers["content-security-policy"] and "frame-ancestors 'none'" in headers["content-security-policy"]
    assert headers["x-content-type-options"] == "nosniff"


def test_lists_targets_and_flags_missing_secrets_without_revealing_any(app: RunningApp) -> None:
    _, _, targets = request(app, "/api/targets")
    assert {"demo-shop", "shopify-store"} <= {t["id"] for t in targets}
    assert next(t for t in targets if t["id"] == "shopify-store")["needsSecret"] == "SHOPIFY_STOREFRONT_PASSWORD"


def test_a_target_whose_settings_do_not_load_stays_in_every_list(
    app: RunningApp, browser: Browser, monkeypatch: pytest.MonkeyPatch
) -> None:
    from exploratest.web import server

    def load(target: str, *args: Any, **kwargs: Any) -> Any:
        if target == "parabank":
            raise ConfigError("local_reset: Extra inputs are not permitted")
        return load_profile(target, *args, **kwargs)

    spec = {"name": "Daily bank", "days": [0], "times": ["03:00"], "enabled": False}
    spec["run"] = {"kind": "explore", "target": "parabank", "mode": "short"}
    status, _, saved = request(app, "/api/schedules", spec)
    assert status == 201
    monkeypatch.setattr(server, "load_profile", load)
    page = browser.new_page()
    try:
        page.goto(f"{app.url}/#/new")
        bank = page.get_by_role("radio", name="ParaBank demo bank")
        expect(bank).to_be_visible()
        expect(bank).to_be_disabled()
        expect(page.get_by_text("close its window and start it again")).to_be_visible()
        expect(page.locator("input[name=target]:checked")).to_be_enabled()  # the others can still run
        expect_accessible(page, "new run with a target that does not load")
        # editing its schedule must not quietly switch it to another target
        page.goto(f"{app.url}/#/schedules/{saved['id']}")
        expect(page.locator("#s-target")).to_have_value("parabank")
        expect(page.get_by_text("close its window and start it again")).to_be_visible()
        expect_accessible(page, "edit a schedule whose target does not load")
    finally:
        page.close()
        request(app, f"/api/schedules/{saved['id']}/delete", {})


def test_rejects_cross_site_and_non_json_requests_to_start_runs(app: RunningApp) -> None:
    body = {"target": "demo-shop", "mode": "short"}
    assert request(app, "/api/runs", body, {"content-type": "text/plain"})[0] == 403
    assert request(app, "/api/runs", body, {"content-type": "application/json", "origin": "https://evil.test"})[0] == 403


def test_validates_the_request_body_and_the_target(app: RunningApp) -> None:
    assert request(app, "/api/runs", {"target": "demo-shop", "mode": "huge"})[0] == 400
    assert request(app, "/api/runs", {"target": "../etc", "mode": "short"})[0] == 400
    assert request(app, "/api/runs", {"target": "nope", "mode": "short"})[0] == 400


def test_regression_pack_starts_empty_and_only_runs_tests_in_it(app: RunningApp) -> None:
    # before any exploration the pack is empty: it only ever holds tests for bugs that were found
    assert request(app, "/api/regression")[2] == []
    assert request(app, "/api/runs", {"kind": "regression", "tests": []})[0] == 400
    assert request(app, "/api/runs", {"kind": "regression", "tests": ["../../evil.py::test_x"]})[0] == 400
    assert request(app, "/api/runs", {"kind": "regression", "tests": ["--alluredir=/tmp"]})[0] == 400
    status, _, body = request(app, "/api/runs", {"kind": "regression", "tests": ["found/demo-shop/test_fp_00000000.py::test_fp_00000000"]})
    assert status == 400 and "Not in the regression pack" in body["error"]


def test_runs_one_exploration_at_a_time_and_serves_its_evidence_safely(app: RunningApp, state: SimpleNamespace) -> None:
    status, _, meta = request(
        app, "/api/runs", {"target": "demo-shop", "mode": "short", "charters": ["landmark-navigation"], "decider": "heuristic", "seed": 3}
    )
    assert status == 202
    assert request(app, "/api/runs", {"target": "demo-shop", "mode": "short"})[0] == 409
    wait_for_idle(app)

    _, _, run = request(app, f"/api/runs/{meta['id']}")
    assert run["meta"]["status"] == "completed", run["meta"]
    broken = next(f for f in run["result"]["findings"] if f["oracle"] == "broken-links")
    status, headers, _ = request(app, f"/api/runs/{meta['id']}/files/{broken['screenshot']}")
    assert status == 200 and headers["content-type"] == "image/png"
    status, headers, body = request(app, f"/api/runs/{meta['id']}/files/{broken['candidate']}")
    assert status == 200 and headers["content-type"].startswith("text/markdown")
    assert "## Steps to reproduce" in body.decode() and "Every link leads to a page that exists." in body.decode()
    for bad in ["..%2F..%2Fpyproject.toml", "..%5C..%5Cpyproject.toml", "meta.json%00.png", "log.txt"]:
        assert request(app, f"/api/runs/{meta['id']}/files/{bad}")[0] == 404, bad
    assert request(app, "/api/runs/..%2F..%2Fetc")[0] == 404
    state.finished_run_id = meta["id"]


# ---------- accessibility and keyboard ----------


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_has_no_axe_violations_on_any_view(app: RunningApp, browser: Browser, state: SimpleNamespace, scheme: str) -> None:
    assert state.finished_run_id
    context = browser.new_context(color_scheme=scheme, viewport={"width": 1280, "height": 900})  # type: ignore[arg-type]
    page = context.new_page()
    shots = scheme == "light"
    SCREENSHOTS.mkdir(parents=True, exist_ok=True)

    page.goto(f"{app.url}/#/new")
    page.get_by_role("checkbox", name=re.compile("Landmark tour")).wait_for()
    expect_accessible(page, "new run")
    page.get_by_text("Advanced options").click()
    expect_accessible(page, "new run (advanced open)")
    if shots:
        page.screenshot(path=SCREENSHOTS / "web-new-run.png", full_page=True)

    page.goto(f"{app.url}/#/regression")
    page.get_by_role("checkbox", name=re.compile(r"^Select all \d+ tests$")).wait_for()
    expect_accessible(page, "regression pack")
    if shots:
        page.screenshot(path=SCREENSHOTS / "web-regression.png", full_page=True)

    page.goto(f"{app.url}/#/runs")
    page.get_by_role("table").wait_for()
    expect_accessible(page, "runs list")

    page.goto(f"{app.url}/#/runs/{state.finished_run_id}")
    page.get_by_role("heading", name=re.compile(r"^Findings \(\d+\)$")).wait_for()
    expect_accessible(page, "run detail")
    page.locator("details.finding summary").first.click()
    expect_accessible(page, "run detail (finding open)")
    if shots:
        page.screenshot(path=SCREENSHOTS / "web-run.png", full_page=True)

    # reflow at 320 CSS px (WCAG 1.4.10): no horizontal scrolling of the page itself
    page.set_viewport_size({"width": 320, "height": 800})
    assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
    context.close()


def test_can_be_used_with_the_keyboard_alone(app: RunningApp, browser: Browser) -> None:
    page = browser.new_page()
    page.goto(f"{app.url}/#/new")
    charter = page.get_by_role("checkbox", name=re.compile("Landmark tour"))
    charter.wait_for()
    assert page.evaluate("() => document.activeElement.tagName") == "BODY"  # first load must not steal focus

    page.keyboard.press("Tab")
    assert page.evaluate("() => document.activeElement.textContent") == "Skip to main content"
    page.keyboard.press("Enter")
    assert page.evaluate("() => document.activeElement.id") == "main"

    for _ in range(40):
        if charter.evaluate("el => el === document.activeElement"):
            break
        page.keyboard.press("Tab")
    page.keyboard.press("Space")
    assert charter.is_checked()
    page.get_by_text("Advanced options").focus()
    page.keyboard.press("Enter")
    page.get_by_label("Decision maker").select_option("heuristic")
    page.get_by_role("button", name="Start run").focus()
    page.keyboard.press("Enter")

    page.wait_for_url(RUN_URL)
    expect(page.locator("h1")).to_be_focused()  # in-app navigation moves focus to the new heading
    page.locator("#run-status").get_by_text("Completed").wait_for(timeout=120_000)  # live update when the run ends
    assert page.get_by_role("table", name=re.compile("Problems found")).is_visible()
    assert page.get_by_role("row", name=re.compile("Broken link")).count() > 0
    wait_for_idle(app)
    page.close()


def test_error_summary_leads_to_the_invalid_field(app: RunningApp, browser: Browser) -> None:
    page = browser.new_page()
    page.goto(f"{app.url}/#/new")
    page.get_by_role("checkbox", name=re.compile("Landmark tour")).wait_for()
    page.get_by_text("Advanced options").click()
    page.get_by_label("Seed").fill("-1")
    page.get_by_role("button", name="Start run").click()
    summary = page.get_by_role("alert")
    expect(summary).to_be_focused()
    assert page.get_by_label("Seed").get_attribute("aria-invalid") == "true"
    summary.get_by_role("link", name=re.compile("Seed must be a whole number")).click()
    assert page.evaluate("() => document.activeElement.id") == "seed"
    page.close()


def test_selects_all_approaches_and_shows_a_mixed_state(app: RunningApp, browser: Browser) -> None:
    page = browser.new_page()
    page.goto(f"{app.url}/#/new")
    all_box = page.get_by_role("checkbox", name=re.compile(r"^Select all \d+ approaches$"))
    all_box.wait_for()
    charters = page.locator('input[name="charter"]')
    n = charters.count()
    assert n == 16  # every approach the Demo Shop supports
    # grouped by category and numbered from 1 in the order shown
    titles = page.locator("fieldset.category .choice .title")
    expect(titles.first).to_have_text("1. Discount code lifecycle")
    expect(titles.last).to_have_text(f"{n}. Duplicate order prevention")
    groups = page.locator("fieldset.category > legend")
    expect(groups).to_have_text(
        [
            "Functional exploration",
            "Boundary and negative testing",
            "Navigation and usability",
            "Resilience and integration",
            "Security and data integrity",
        ]
    )
    expect(page.locator("#charters-count")).to_contain_text("None ticked")
    all_box.check()
    assert all(charters.nth(i).is_checked() for i in range(n))
    assert page.locator("#charters-count").text_content() == f"{n} of {n} ticked. All {n} run, up to 20 steps each."
    assert page.get_by_role("checkbox", name=re.compile(r"^1\. ")).count() == 1  # approaches are numbered
    charters.first.uncheck()
    assert all_box.evaluate("el => el.indeterminate") and not all_box.is_checked()
    all_box.check()  # a mixed box ticks everything
    assert charters.first.is_checked()
    all_box.uncheck()
    assert not any(charters.nth(i).is_checked() for i in range(n))
    page.close()


# ---------- regression pack ----------


def test_each_bug_found_has_a_test_linked_from_its_run(app: RunningApp, browser: Browser, state: SimpleNamespace) -> None:
    page = browser.new_page()
    page.goto(f"{app.url}/#/runs/{state.finished_run_id}")
    page.get_by_role("heading", name=re.compile(r"^Findings \(\d+\)$")).wait_for()
    assert int(page.locator("#tests-added").text_content() or "0") > 0
    broken = page.locator("details.finding", has_text="Broken link").first
    broken.locator("summary").click()
    expect(broken.get_by_text(re.compile("added to the pack by this run|already in the pack"))).to_have_count(1)
    expect(broken.locator("code", has_text=re.compile(r"^found/demo-shop/test_fp_[0-9a-f]{8}\.py$"))).to_have_count(1)
    page.close()


def test_runs_the_selected_bug_tests_which_fail_while_their_bugs_are_present(app: RunningApp, browser: Browser) -> None:
    wait_for_idle(app)
    context = browser.new_context()
    page = context.new_page()
    page.goto(f"{app.url}/#/regression")
    all_box = page.get_by_role("checkbox", name=re.compile(r"^Select all \d+ tests$"))
    all_box.wait_for()
    assert all_box.is_checked()  # every test is ticked by default
    # grouped into the five approach categories of the New run page
    legends = page.locator("fieldset.category > legend").all_text_contents()
    assert [re.sub(r" \(\d+ tests?\)$", "", x) for x in legends[:5]] == [
        "Functional exploration",
        "Boundary and negative testing",
        "Navigation and usability",
        "Resilience and integration",
        "Security and data integrity",
    ]
    # laid out like New run: in each category, the tests of one approach together, with their details in a table to open
    groups = page.locator("fieldset.category fieldset.pack-section")
    expect(groups.first.locator("legend")).to_have_text(re.compile(r"^.+ \(\d+ tests?\)$"))
    tints = page.locator("fieldset.category").evaluate_all("(all) => all.map((e) => getComputedStyle(e).backgroundColor)")
    assert set(tints) == {"rgb(237, 245, 255)"}, "every section is light blue"
    # labelled as the bug, or as a test case around it, which is listed after its bug and says only what it does differently
    broken = page.get_by_role("checkbox", name=re.compile(r"^Bug \d+\. Broken link: \/shipping returns 404"))
    expect(broken).to_have_count(1)
    labels = page.locator("fieldset.pack-section .choice label").evaluate_all(
        "(all) => all.map((e) => [e.querySelector('.kind').textContent, e.querySelector('.meta').textContent.match(/fp-[0-9a-f]{8}/)[0], e.htmlFor])"
    )
    assert {kind for kind, _, _ in labels} == {"Bug", "Test case around the bug"}
    bug = ""
    for kind, fingerprint, box in labels:
        assert (kind == "Test case around the bug") == ("_around_" in box)
        bug = fingerprint if kind == "Bug" else bug
        assert fingerprint == bug, "a test case follows its own bug"
    assert " — around: " not in "".join(page.locator("fieldset.pack-section .choice .title").all_text_contents())
    expect(page.locator(".history").first).to_contain_text("Found by")  # history from SQLite
    # the pack is versioned: adding defects made this version, and each earlier version can be downloaded
    _, _, packs = request(app, "/api/regression/packs")
    assert [p["target"] for p in packs] == ["demo-shop", "parabank", "shopify-store"]  # one for each target
    pack = packs[0]
    expect(page.get_by_role("radio").first).to_have_accessible_name(re.compile("^ParaBank demo bank"))  # listed first
    expect(page.get_by_role("radio", name=re.compile(r"^Demo Shop"))).to_be_checked()  # the first with any tests
    assert (pack["daysToRetire"], pack["passesToRetire"]) == (7, 3) and pack["versions"][-1]["added"]
    expect(page.locator("#pack-version")).to_have_text(f"Current version: {pack['version']}.")
    versions = page.get_by_role("table", name=re.compile("Versions of the Demo Shop .* regression pack")).locator("tbody tr")
    expect(versions).to_have_count(len(pack["versions"]))
    expect(versions.first).to_contain_text("Current version")
    groups.first.get_by_text("History and test files", exact=True).click()
    expect(groups.first.get_by_role("cell", name="0 of 7 days, 0 runs").first).to_be_visible()
    for v in pack["versions"][:-1]:
        status, headers, _ = request(app, f"/api/regression/archive/demo-shop/{v['archive'].split('/')[-1]}")
        assert status == 200 and headers["content-type"] == "application/zip"
    for bad in ["demo-shop/regression-pack-demo-shop-v9.9.9.zip", "demo-shop/..%2Fpack.json", "demo-shop/pack.json", "pack.json"]:
        assert request(app, f"/api/regression/archive/{bad}")[0] == 404, bad
    expect_accessible(page, "regression pack with versions")
    page.get_by_role("radio", name=re.compile(r"^Shopify QA store")).check()  # another target's pack is separate
    expect(page.get_by_role("heading", name=re.compile(r"^Shopify QA store .* pack$"))).to_be_visible()
    expect(page.get_by_text("No bugs have been found yet, so the pack is empty.")).to_be_visible()
    expect_accessible(page, "empty regression pack of a target")
    page.get_by_role("radio", name=re.compile(r"^Demo Shop")).check()

    all_box.uncheck()
    page.get_by_role("button", name="Run selected tests").click()
    summary = page.get_by_role("alert")
    expect(summary).to_be_focused()
    assert "Select at least one test" in (summary.text_content() or "")

    broken.check()
    assert re.fullmatch(r"1 of \d+ tests selected\.", page.locator("#tests-count").text_content() or "")
    page.get_by_role("button", name="Run selected tests").click()
    page.wait_for_url(RUN_URL)
    page.locator("#run-status").get_by_text("Completed").wait_for(timeout=120_000)
    rows = page.get_by_role("table", name=re.compile("Result of each selected test")).locator("tbody tr")
    expect(rows).to_have_count(1)
    expect(rows.locator(".badge", has_text="Failed")).to_have_count(1)  # this web app runs the Demo Shop with its bugs on
    page.locator("details.finding summary").first.click()
    expect(page.get_by_text(re.compile(r"Bug fp-[0-9a-f]{8} is still present: Broken link")).first).to_be_visible()
    expect_accessible(page, "regression run")

    page.goto(f"{app.url}/#/runs")
    page.get_by_role("row", name=re.compile(r"Regression pack .*0 of 1 passed, 1 failed")).wait_for()
    wait_for_idle(app)
    context.close()


def test_tests_from_earlier_versions_can_be_added_back_by_hand(app: RunningApp, browser: Browser) -> None:
    from exploratest.pack import pack_defects, retire_passed

    wait_for_idle(app)
    pack = Path(app.server.app.env["EXPLORATEST_REGRESSION_DIR"])
    broken = next(d for d in pack_defects(pack, "demo-shop") if d.defect.title.startswith("Broken link"))
    passed = dict.fromkeys(broken.tests, "passed")
    assert retire_passed(pack, "demo-shop", [(f"2999-01-0{n}T00:00:00+00:00", passed) for n in (8, 4, 1)])

    page = browser.new_page()
    page.goto(f"{app.url}/#/regression")
    box = page.get_by_role("checkbox", name=re.compile(r"^Broken link: .*Retired in version"))
    box.wait_for()
    assert not box.is_checked()  # nothing is added unless it is ticked
    button = page.get_by_role("button", name="Add selected tests to the pack")
    button.click()
    expect(page.get_by_text("Tick at least one defect to add its tests.")).to_be_visible()
    expect_accessible(page, "regression pack with tests to add back")
    box.check()
    button.click()
    expect(page.locator("#pack-message")).to_contain_text("Added back 1 defect(s) by hand", timeout=60_000)  # the pack is listed again
    expect(page.locator("h1")).to_be_focused()
    expect(page.locator("#archived-none")).to_be_visible()
    assert broken.bug_test in {t["id"] for t in request(app, "/api/regression")[2]}
    assert request(app, "/api/regression/restore", {"target": "demo-shop", "defects": ["demo-shop/fp-00000000"]})[0] == 400
    assert request(app, "/api/regression/restore", {"target": "demo-shop", "defects": []})[0] == 400
    page.close()


# ---------- Schedules ----------


def explore_schedule(name: str, times: list[str], **over: Any) -> dict[str, Any]:
    run = {
        "kind": "explore",
        "target": "demo-shop",
        "mode": "short",
        "charters": ["landmark-navigation"],
        "decider": "heuristic",
        "seed": 1,
    }
    return {"name": name, "run": run, "days": list(range(7)), "times": times, **over}


def test_schedules_are_validated_and_managed_through_the_api(app: RunningApp) -> None:
    status, _, body = request(app, "/api/schedules", {"name": "Bad", "run": {"kind": "regression"}, "days": [0], "times": ["24:00"]})
    assert status == 400 and '"24:00" is not a 24-hour time' in body["error"]
    status, _, body = request(
        app, "/api/schedules", explore_schedule("Bad target", ["02:00"], run={"kind": "explore", "target": "nope", "mode": "short"})
    )
    assert status == 400 and "not found" in body["error"]
    status, _, body = request(
        app,
        "/api/schedules",
        {"name": "Bad tests", "run": {"kind": "regression", "tests": ["found/x/test_fp_1.py::t"]}, "days": [0], "times": ["02:00"]},
    )
    assert status == 400 and "Not in the regression pack" in body["error"]
    status, _, _ = request(
        app, "/api/schedules", explore_schedule("x", ["02:00"]), {"content-type": "application/json", "origin": "https://evil.test"}
    )
    assert status == 403

    status, _, created = request(app, "/api/schedules", explore_schedule("Twice a day", ["18:30", "6:00"], days=[0, 1, 2, 3, 4]))
    assert status == 201 and created["times"] == ["06:00", "18:30"] and created["when"] == "Weekdays at 06:00, 18:30"
    assert created["enabled"] and created["nextRunAt"]
    sid = created["id"]
    status, _, paused = request(app, f"/api/schedules/{sid}/pause", {})
    assert status == 200 and not paused["enabled"] and paused["nextRunAt"] is None
    status, _, edited = request(app, f"/api/schedules/{sid}", explore_schedule("Every evening", ["19:00"], enabled=True))
    assert status == 200 and edited["name"] == "Every evening" and edited["enabled"]
    assert [s["name"] for s in request(app, "/api/schedules")[2]] == ["Every evening"]
    assert request(app, f"/api/schedules/{sid}/delete", {})[0] == 200
    assert request(app, f"/api/schedules/{sid}/pause", {})[0] == 404
    assert request(app, "/api/schedules")[2] == []


def test_due_schedules_start_their_runs_one_at_a_time(app: RunningApp) -> None:
    from datetime import datetime, timedelta

    wait_for_idle(app)
    now = datetime.now()
    due = (now - timedelta(minutes=1)).strftime("%H:%M")
    _, _, first = request(app, "/api/schedules", explore_schedule("First", [due]))
    _, _, second = request(app, "/api/schedules", explore_schedule("Second", [due]))
    # Both fall due at the same minute: the first starts, the second waits in the queue until the first finishes.
    scheduler = app.server.app.scheduler
    scheduler.last_check = now - timedelta(minutes=2)
    scheduler.tick(now)
    listed = {s["name"]: s for s in request(app, "/api/schedules")[2]}
    assert listed["First"]["lastStatus"] == "running" and listed["Second"]["queued"]
    deadline = time.time() + 240
    while time.time() < deadline:
        listed = {s["name"]: s for s in request(app, "/api/schedules")[2]}
        if listed["Second"]["lastStatus"] == "completed" and app.is_idle():
            break
        time.sleep(0.5)
    assert listed["First"]["lastStatus"] == "completed" and listed["Second"]["lastStatus"] == "completed"
    runs = {r["id"]: r for r in request(app, "/api/runs")[2]}
    for s in (first, second):
        run = runs[listed[s["name"]]["lastRunId"]]
        assert run["trigger"] == {"type": "schedule", "scheduleId": s["id"], "name": s["name"]} and run["status"] == "completed"

    # Run now starts the schedule's run by hand, straight away.
    status, _, meta = request(app, f"/api/schedules/{first['id']}/run", {})
    assert status == 202 and meta["trigger"] == {"type": "manual", "scheduleId": first["id"], "name": "First"}
    assert request(app, f"/api/schedules/{second['id']}/run", {})[0] == 409  # one run at a time
    wait_for_idle(app)
    for s in (first, second):
        request(app, f"/api/schedules/{s['id']}/delete", {})


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_schedules_can_be_added_from_an_accessible_form(app: RunningApp, browser: Browser, scheme: str) -> None:
    context = browser.new_context(color_scheme=scheme, viewport={"width": 1280, "height": 900})  # type: ignore[arg-type]
    page = context.new_page()
    page.goto(f"{app.url}/#/schedules")
    page.get_by_role("heading", name="Schedules").wait_for()
    expect_accessible(page, "schedules (empty)")
    page.get_by_role("link", name="Add a schedule").click()
    expect(page.locator("h1")).to_be_focused()
    page.get_by_role("checkbox", name=re.compile("Landmark tour")).wait_for()
    expect_accessible(page, "add schedule (exploration)")

    # errors: no name, a bad time, no days
    page.get_by_label("Times").fill("7pm")
    page.get_by_role("checkbox", name="Every day").uncheck()
    page.get_by_role("button", name="Save schedule").click()
    summary = page.get_by_role("alert")
    expect(summary).to_be_focused()
    for text in ("Enter a name for the schedule", '"7pm" is not a 24-hour time', "Choose at least one day"):
        expect(summary).to_contain_text(text)
    assert page.get_by_label("Times").get_attribute("aria-invalid") == "true"
    expect_accessible(page, "add schedule (errors)")
    summary.get_by_role("link", name=re.compile("not a 24-hour time")).click()
    assert page.evaluate("() => document.activeElement.id") == "s-times"

    # a regression schedule for the whole pack, twice a day on weekdays
    page.get_by_label("Name").fill(f"Pack twice a day ({scheme})")
    page.get_by_role("radio", name=re.compile("^Regression pack")).check()
    expect(page.get_by_role("radio", name=re.compile("^Every target's regression pack"))).to_be_checked()
    page.get_by_role("radio", name=re.compile("^Only the Demo Shop .*pack")).check()
    expect(page.get_by_label("Target", exact=True)).to_be_hidden()
    expect_accessible(page, "add schedule (regression)")
    for day in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday"):
        page.get_by_role("checkbox", name=day, exact=True).check()
    page.get_by_label("Times").fill("06:00, 18:30")
    page.get_by_role("button", name="Save schedule").click()

    page.wait_for_url(re.compile(r"#/schedules$"))
    row = page.get_by_role("row", name=re.compile(f"Pack twice a day \\({scheme}\\)"))
    expect(row).to_contain_text("Regression: the whole demo-shop pack")
    expect(row).to_contain_text("Weekdays at 06:00, 18:30")
    expect(row).to_contain_text("Active")
    expect_accessible(page, "schedules list")
    if scheme == "light":
        page.screenshot(path=SCREENSHOTS / "web-schedules.png", full_page=True)
    row.get_by_role("button", name=re.compile("^Pause")).click()
    expect(page.get_by_role("row", name=re.compile(f"Pack twice a day \\({scheme}\\)"))).to_contain_text("Paused")
    page.set_viewport_size({"width": 320, "height": 800})
    assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
    page.on("dialog", lambda d: d.accept())
    page.get_by_role("button", name=re.compile(f"^Delete Pack twice a day \\({scheme}\\)")).click()
    expect(page.get_by_text("No schedules yet.")).to_be_visible()
    context.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_reports_show_the_runs_with_charts_and_their_data(app: RunningApp, browser: Browser, state: SimpleNamespace, scheme: str) -> None:
    assert state.finished_run_id
    wait_for_idle(app)
    status, _, data = request(app, "/api/reports")
    assert status == 200 and set(data) == {"demo-shop"}  # a set of reports for each target with runs
    data = data["demo-shop"]
    assert set(data["reports"]) == {"exploratory", "regression", "scenarios", "defects"}
    assert data["sources"]["explorations"] >= 1
    charts = [b for blocks in data["reports"].values() for b in blocks if b["type"] == "chart"]
    status, headers, _ = request(app, f"/api/reports/demo-shop/charts/{charts[0]['name']}-{scheme}.svg")
    assert status == 200 and headers["content-type"].startswith("image/svg+xml")
    assert request(app, "/api/reports/demo-shop/charts/no-such-chart-light.svg")[0] == 404
    assert request(app, "/api/reports/nope/charts/no-such-chart-light.svg")[0] == 404

    # The report pages: the same HTML as on GitHub Pages, under the app's strict Content-Security-Policy.
    status, headers, _ = request(app, "/qa-reports/qa-reports.css")
    assert status == 200 and headers["content-type"].startswith("text/css")
    for bad in ["/qa-reports/..%2Fmeta.json", "/qa-reports/demo-shop/charts/../../meta.json", "/qa-reports/nope.html"]:
        assert request(app, bad)[0] == 404, bad

    context = browser.new_context(color_scheme=scheme, viewport={"width": 1280, "height": 900})  # type: ignore[arg-type]
    page = context.new_page()
    errors: list[str] = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)  # a CSP violation is a console error
    page.goto(f"{app.url}/#/new")
    page.get_by_role("link", name="Reports", exact=True).click()
    expect(page).to_have_url(re.compile(r"/qa-reports/$"))
    expect(page.get_by_role("heading", level=1, name="QA Reports")).to_be_visible()
    expect(page.get_by_text("QA verdict")).to_be_visible()
    expect_accessible(page, "reports index")
    # the Target box chooses whose reports are shown, with no script; the Shopify store has none in this app
    demo, store = page.locator(".for-demo-shop"), page.locator(".for-shopify-store")
    expect(page.get_by_role("radio", name=re.compile("^Demo Shop"))).to_be_checked()
    expect(demo).to_be_visible()
    look = "(e) => { const s = getComputedStyle(e); return [s.fontSize, s.color, s.fontWeight] }"
    assert page.locator(".sub").evaluate(look) == page.locator("fieldset .choice label").first.evaluate(look), (
        "the intro matches the Target text"
    )
    blue, white = ("rgb(29, 78, 216)", "rgb(255, 255, 255)") if scheme == "light" else ("rgb(138, 180, 248)", "rgb(26, 26, 25)")
    expect(page.get_by_role("group", name="Target")).to_have_css("background-color", white)
    # the four reports are blue buttons between the target's title and its figures
    order = demo.evaluate("(card) => [...card.children].map((e) => e.className || e.tagName)")
    assert order == ["H2", "links", "kpis"]
    buttons = demo.locator(".links a")
    expect(buttons).to_have_count(4)
    expect(buttons.first).to_have_css("background-color", blue)
    expect(store).to_be_hidden()
    page.get_by_role("radio", name=re.compile("^Shopify QA store")).check()
    expect(demo).to_be_hidden()
    expect(store).to_contain_text("No runs yet")
    expect_accessible(page, "reports index, target with no runs")
    page.get_by_role("radio", name=re.compile("^Demo Shop")).check()
    page.get_by_role("link", name=re.compile("^Demo Shop")).click()
    expect(page).to_have_url(re.compile(r"/qa-reports/demo-shop/index\.html$"))
    expect(page.locator("p.target strong")).to_have_text(re.compile("^Demo Shop"))
    expect_accessible(page, "one target's reports index")
    for name in [
        "Exploratory Automation Execution Report",
        "Regression Automation Execution Report",
        "Test Scripts and Scenarios",
        "Defect and QA Summary",
    ]:
        # a report has two buttons under its title, All targets and Index; the reports are opened from the index
        page.get_by_role("navigation", name="QA reports").get_by_role("link", name="Index").click()
        page.get_by_role("main").get_by_role("link", name=re.compile(name.split()[0])).click()
        expect(page.get_by_role("navigation", name="QA reports").get_by_role("link")).to_have_text(["All targets", "Index"])
        order = page.evaluate("() => [...document.querySelector('main').children].slice(0, 3).map((e) => e.className || e.tagName)")
        assert order == ["H1", "links", "target"], name
        expect(page.locator("p.target")).to_have_text(re.compile("^Target: Demo Shop"))
        expect(page.get_by_role("heading", level=1, name=name, exact=True)).to_be_visible()
        page.wait_for_function("() => [...document.querySelectorAll('.viz img')].every((i) => i.complete && i.naturalWidth > 0)")
        assert page.locator(".kpis .kpi").count() >= 5, name
        page.locator(".viz details summary").first.click()  # each chart's data as a table
        expect(page.locator(".viz details[open] table").first).to_be_visible()
        expect_accessible(page, name)
        if scheme == "light" and name.startswith("Defect"):
            page.screenshot(path=SCREENSHOTS / "web-reports.png", full_page=False)
        page.set_viewport_size({"width": 320, "height": 800})
        assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1"), name
        page.set_viewport_size({"width": 1280, "height": 900})
    primary = page.get_by_role("navigation", name="Primary")  # the app's header links are on the report pages too
    bold = "(nav) => [...nav.querySelectorAll('a')].every((a) => getComputedStyle(a).fontWeight === '700')"
    assert primary.evaluate(bold), "every menu link is bold on the report pages"
    expect(primary.get_by_role("link", name="Reports")).to_have_attribute("aria-current", "page")
    primary.get_by_role("link", name="Schedules").click()
    expect(page.get_by_role("heading", level=1, name="Schedules")).to_be_visible()
    assert primary.evaluate(bold), "and on the app's pages"
    page.go_back()
    page.get_by_role("link", name="Exploratest: back to the app").click()
    expect(page.get_by_role("heading", level=1, name="Start an exploration run")).to_be_visible()
    assert errors == []
    context.close()


def test_a_page_left_while_loading_never_draws_over_the_next_page(app: RunningApp, browser: Browser) -> None:
    page = browser.new_page()
    # Hold back the regression pack's response, so the user leaves the page while it is still loading.
    held: list[Any] = []
    page.route("**/api/regression", lambda route: held.append(route))
    page.goto(f"{app.url}/#/regression")
    expect(page.get_by_role("heading", level=1, name="Regression pack")).to_be_visible()
    page.get_by_role("navigation", name="Primary").get_by_role("link", name="New run").click()
    expect(page.get_by_role("heading", level=1, name="Start an exploration run")).to_be_visible()
    page.wait_for_function("n => n > 0", arg=1)
    assert held, "the regression pack request was made"
    held[0].continue_()
    page.wait_for_timeout(1500)  # the late response arrives
    expect(page.get_by_role("heading", level=1, name="Start an exploration run")).to_be_visible()
    expect(page.get_by_role("heading", level=1, name="Regression pack")).to_have_count(0)
    page.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_new_run_lists_the_banks_test_pack_in_the_testing_categories(app: RunningApp, browser: Browser, scheme: str) -> None:
    assert request(app, "/api/test-pack?target=demo-shop")[2]["sections"] == []
    assert request(app, "/api/test-pack?target=nowhere")[0] == 400
    status, _, pack = request(app, "/api/test-pack?target=parabank")
    tests = [t for s in pack["sections"] for t in s["tests"]]
    assert status == 200 and len(pack["sections"]) == 13 and len(tests) == 150
    targets = request(app, "/api/targets")[2]
    ai = next(t["ai"] for t in targets if t["id"] == "parabank")
    context = browser.new_context(color_scheme=scheme, viewport={"width": 1280, "height": 900})  # type: ignore[arg-type]
    page = context.new_page()
    # as if the bank's sign-in were set, so that the form can be sent; no run is started
    page.route("**/api/targets", lambda route: route.fulfill(json=[{**t, "needsSecret": None} for t in targets]))
    sent: list[Any] = []

    def start(route: Any) -> None:
        sent.append(route.request.post_data_json)
        route.fulfill(status=409, json={"error": "Another run is in progress"})

    page.route("**/api/runs", start)
    page.goto(f"{app.url}/#/new")
    expect(page.get_by_role("link", name="Test packs")).to_have_count(0)  # its page is gone
    # the bank is listed first, and is selected when it can run
    expect(page.locator('input[name="target"]').first).to_have_accessible_name(re.compile("^ParaBank demo bank"))
    expect(page.locator('input[name="target"]').first).to_be_checked()
    page.get_by_role("radio", name=re.compile("^Demo Shop")).check()
    expect(page.locator("#charter-cart-quantity-boundaries")).to_be_visible()  # the shop keeps its list of approaches
    page.get_by_role("radio", name=re.compile("^ParaBank demo bank")).check()
    expect(page.get_by_role("group", name="Exploratory tests")).to_be_visible()
    tints = page.locator("fieldset.category").evaluate_all("(all) => all.map((e) => getComputedStyle(e).backgroundColor)")
    assert len(tints) == 5 and set(tints) == {"rgb(237, 245, 255)" if scheme == "light" else "rgb(23, 34, 51)"}

    white = "rgb(255, 255, 255)" if scheme == "light" else "rgb(28, 31, 38)"
    outer = page.locator("form > fieldset").evaluate_all("(all) => all.map((e) => getComputedStyle(e).backgroundColor)")
    assert outer == [white] * 3, "target, depth and the tests are white boxes"
    # laid out like the shops' approaches: numbered tick boxes in each category, for the tests the agent can run
    for name in CATEGORIES.values():
        own = [t for t in tests if t["type"] == name.split()[0]]
        group = page.get_by_role("group", name=name, exact=True)
        expect(group.get_by_role("checkbox")).to_have_count(sum(bool(t["charters"]) for t in own))
        expect(group.locator("fieldset")).to_have_count(0)
        expect(group.locator("tbody tr")).to_have_count(len(own))  # every test, those done by hand too
    titles = page.locator("fieldset.category .choice .title").all_text_contents()
    assert [int(x.split(".")[0]) for x in titles] == list(range(1, len(titles) + 1))
    boundary = page.get_by_role("group", name="Boundary and negative testing")
    expect(boundary.get_by_role("checkbox", name=re.compile(r"^\d+\. Attempt negative-value transfer"))).to_be_visible()
    expect(page.get_by_text(re.compile("^Claude is off" if not ai["ready"] else r"^Claude \(claude-opus-5-6\)"))).to_be_visible()
    if scheme == "light":
        page.screenshot(path=SCREENSHOTS / "web-parabank-tests.png")
    expect_accessible(page, "new run (ParaBank)")
    boundary.get_by_text(re.compile(r"^Steps, and \d+ tests to do by hand$")).click()
    expect(boundary.get_by_role("row", name=re.compile("^TRF-07"))).to_contain_text("Enter -1 and submit.")
    page.get_by_text("Objectives, risk areas and charters").click()
    expect(page.get_by_text("Charter: Concurrent financial transactions (High priority)")).to_be_visible()
    page.get_by_text("Execution template, defect classification and exit criteria").click()
    expect(page.get_by_role("heading", name="Exit Criteria")).to_be_visible()
    expect_accessible(page, "new run (ParaBank, opened)")

    # the ticked tests' approaches run, each once; with none ticked the planner chooses
    count = page.locator("#charters-count")
    expect(count).to_contain_text("None ticked")
    for name in ["Attempt zero-value transfer", "Attempt negative-value transfer", "Submit repeated payments"]:
        page.get_by_role("checkbox", name=re.compile(name)).check()
    expect(count).to_contain_text("They use 2 of the agent's approaches")
    button = page.get_by_role("button", name="Start run")
    button.click()
    expect(page.get_by_role("alert")).to_contain_text("Another run is in progress")
    assert sent[0]["target"] == "parabank" and sorted(sent[0]["charters"]) == ["bank-repeated-payments", "bank-transfer-boundaries"]
    page.get_by_role("checkbox", name=re.compile(r"^Select all \d+ tests$")).check()
    expect(count).to_contain_text("They use 14 of the agent's approaches")

    page.set_viewport_size({"width": 320, "height": 800})
    assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
    # another target has its own approaches, and nothing of the bank's is sent with them
    page.get_by_role("radio", name=re.compile("^Shopify QA store")).check()
    expect(page.locator("#pack-notes")).to_be_empty()
    expect(count).to_contain_text("None ticked")
    button.click()
    page.wait_for_function("() => document.querySelector('.error-summary').textContent.includes('Another run')")
    assert sent[-1]["target"] == "shopify-store" and "charters" not in sent[-1]
    context.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_runs_are_shown_25_to_a_page(app: RunningApp, browser: Browser, scheme: str) -> None:
    def runs(n: int) -> list[dict[str, Any]]:
        run = {"options": {"target": "demo-shop", "mode": "short"}, "status": "completed", "startedAt": "2026-12-22T10:00:00+00:00"}
        return [{**run, "id": f"20261222-10{i // 60:02}{i % 60:02}-abcd"} for i in reversed(range(n))]

    listed = runs(130)
    context = browser.new_context(color_scheme=scheme, viewport={"width": 1280, "height": 900})  # type: ignore[arg-type]
    page = context.new_page()
    page.route("**/api/runs", lambda route: route.fulfill(json=listed))
    page.goto(f"{app.url}/#/runs")
    rows, pages = page.locator("tbody tr"), page.get_by_role("navigation", name="Pages of runs")
    expect(rows).to_have_count(25)
    expect(rows.first).to_contain_text(listed[0]["id"])
    expect(page.get_by_text("Runs 1 to 25 of 130, newest first")).to_be_visible()
    expect(pages.get_by_role("link")).to_have_text(["Page 1", "Page 2", "Page 6", "Next page"])
    expect(pages.get_by_role("link", name="Page 1")).to_have_attribute("aria-current", "page")
    expect_accessible(page, "runs, page 1")

    pages.get_by_role("link", name="Next page").press("Enter")
    expect(page.get_by_text("Runs 26 to 50 of 130, newest first")).to_be_visible()
    expect(rows.first).to_contain_text(listed[25]["id"])
    expect(page.get_by_role("heading", name="Runs", exact=True)).to_be_focused()
    page.reload()  # the page has its own address
    expect(page).to_have_title(re.compile(r"Runs \(page 2 of 6\)"))
    pages.get_by_role("link", name="Page 6").click()
    expect(rows).to_have_count(5)
    expect(pages.get_by_role("link", name="Next page")).to_have_count(0)
    page.go_back()
    expect(page.get_by_text("Runs 26 to 50 of 130, newest first")).to_be_visible()
    page.set_viewport_size({"width": 320, "height": 800})
    assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")

    # a page past the end shows the last one, and a list that fits on one page has no page links
    page.goto(f"{app.url}/#/runs?page=99")
    expect(page.get_by_text("Runs 126 to 130 of 130, newest first")).to_be_visible()
    listed[:] = runs(25)
    page.goto(f"{app.url}/#/runs")
    expect(page.get_by_text("25 runs, newest first")).to_be_visible()
    expect(pages).to_have_count(0)
    context.close()


@pytest.mark.parametrize("path", ["new", "schedules/new"])
def test_a_slow_list_never_replaces_the_chosen_targets_approaches(app: RunningApp, browser: Browser, path: str) -> None:
    page = browser.new_page()
    # Hold back the first target's approaches until another target has been chosen and its approaches are shown.
    held: list[Any] = []
    page.route("**/api/charters?target=demo-shop", lambda route: held.append(route))
    with page.expect_request("**/api/charters?target=demo-shop"):
        page.goto(f"{app.url}/#/{path}")
    if path == "new":
        page.get_by_role("radio", name=re.compile("^ParaBank demo bank")).check()
    else:
        page.get_by_label("Target", exact=True).select_option("parabank")
    bank = page.get_by_role("checkbox", name=re.compile("Money transfer boundaries|Attempt negative-value transfer")).first
    expect(bank).to_be_visible()
    with page.expect_response("**/api/charters?target=demo-shop"):
        held[0].continue_()
    page.wait_for_timeout(500)  # time for the late response to be drawn, if it were going to be
    expect(bank).to_be_visible()
    expect(page.get_by_role("checkbox", name=re.compile("Discount code lifecycle"))).to_have_count(0)
    page.close()
