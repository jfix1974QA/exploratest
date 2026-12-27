from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import pytest

from exploratest import charts
from exploratest.report_site import APP_LINKS, PAGES, write_site, write_target_reports
from exploratest.reports import (
    FILES,
    all_targets,
    build_reports,
    build_target_reports,
    chart_blocks,
    compact_exploration,
    compact_regression,
    describe_step,
    load_history,
    render_chart,
    write_markdown,
)

CHARTERS = [
    {
        "id": "cart",
        "title": "Cart quantity boundaries",
        "area": "cart",
        "technique": "boundaries",
        "mission": {"explore": "the cart", "with": "numbers", "discover": "maths bugs"},
    },
    {"id": "a11y", "title": "Accessibility sweep", "area": "accessibility", "technique": "audit", "mission": {}},
    {"id": "never", "title": "Never run", "area": "search", "technique": "tour", "mission": {}},
]


def step(i: int, verdict: str = "as-expected") -> dict[str, Any]:
    return {
        "index": i,
        "action": {"type": "fill", "value": "-1", "expected": "The quantity is refused or corrected"},
        "code": 'page.get_by_role("spinbutton", name="Quantity").fill("-1")',
        "ok": True,
        "urlBefore": "http://shop/cart",
        "urlAfter": "http://shop/cart",
        "evaluation": {"verdict": verdict, "actual": "The total went negative", "reason": "", "by": "rules"},
    }


def exploration(run_id: str, started: str, bug: bool, tests: str = "created") -> dict[str, Any]:
    findings = (
        [
            {
                "fingerprint": "fp-0000abcd",
                "oracle": "cart-math",
                "rule": "negative-total",
                "severity": "sev-high",
                "title": "Cart total is negative",
                "detail": "Total was -£5.00",
                "url": "http://shop/cart",
                "charterId": "cart",
                "steps": [step(1, "unexpected")],
                "screenshot": "shot.png",
            }
        ]
        if bug
        else []
    )
    return {
        "id": run_id,
        "target": "demo-shop",
        "mode": "short",
        "decider": "heuristic",
        "seed": 1,
        "startedAt": started,
        "finishedAt": started,
        "findings": findings,
        "sessions": [
            {
                "charterId": "cart",
                "status": "completed",
                "stopReason": "Budget used",
                "durationMs": 2000,
                "steps": [step(1, "unexpected" if bug else "as-expected"), step(2)],
            },
            {"charterId": "a11y", "status": "completed", "stopReason": "Done", "durationMs": 1000, "steps": [step(1)]},
        ],
        "regressionTests": [
            {
                "fingerprint": "fp-0000abcd",
                "title": "Cart total is negative",
                "file": "found/demo-shop/test_fp_0000abcd.py",
                "status": tests,
            }
        ]
        if bug
        else [],
    }


def regression(run_id: str, started: str, outcome: str) -> dict[str, Any]:
    return {
        "id": run_id,
        "startedAt": started,
        "finishedAt": started,
        "summary": {"total": 1, "passed": int(outcome == "passed"), "failed": int(outcome == "failed"), "flaky": 0, "skipped": 0},
        "tests": [
            {
                "id": "found/demo-shop/test_fp_0000abcd.py::test_fp_0000abcd",
                "title": "[fp-0000abcd] Cart total is negative",
                "file": "found/demo-shop/test_fp_0000abcd.py",
                "fingerprint": "fp-0000abcd",
                "outcome": outcome,
                "durationMs": 900,
            }
        ],
    }


@pytest.fixture
def runs(tmp_path: Path) -> Path:
    def write(name: str, file: str, data: dict[str, Any]) -> None:
        (tmp_path / "runs" / name).mkdir(parents=True)
        (tmp_path / "runs" / name / file).write_text(json.dumps(data), encoding="utf-8")

    write("e1", "run.json", exploration("e1", "2026-12-01T10:00:00Z", bug=True))
    (tmp_path / "runs" / "e1" / "shot.png").write_bytes(b"\x89PNG fake")
    write("r1", "regression.json", regression("r1", "2026-12-01T11:00:00Z", "failed"))
    write("r2", "regression.json", regression("r2", "2026-12-02T11:00:00Z", "passed"))
    write("e2", "run.json", exploration("e2", "2026-12-03T10:00:00Z", bug=False))
    return tmp_path / "runs"


def test_reports_count_execution_coverage_and_defect_status(runs: Path) -> None:
    history = load_history([runs])
    assert [r["id"] for r in history["explorations"]] == ["e1", "e2"]
    assert [r["id"] for r in history["regressions"]] == ["r1", "r2"]
    report = build_reports(history, CHARTERS, [], {"demo-shop": ["cart", "accessibility", "search"]}, {"demo-shop": "Demo Shop (local)"})
    blocks = report["reports"]
    # every run, defect and test case names its target
    demo = "Demo Shop (local) · demo-shop"
    assert report["targets"] == [demo]
    runs_table = next(b for b in blocks["regression"] if b["type"] == "table" and b["caption"] == "Every regression run")
    assert runs_table["columns"][2] == "Target" and {r[2] for r in runs_table["rows"]} == {demo}
    assert all(f"Target: {demo}" in b["meta"] for b in blocks["scenarios"] if b["type"] == "record")
    assert all(["Target", demo] in b["fields"] for b in blocks["defects"] if b["type"] == "record")

    def kpi(key: str, label: str) -> str:
        return next(i["value"] for b in blocks[key] if b["type"] == "kpis" for i in b["items"] if i["label"] == label)

    assert kpi("exploratory", "Sessions executed") == "4"
    assert kpi("exploratory", "Pass rate") == "75.0%"  # 1 of 4 sessions found a bug
    assert kpi("exploratory", "Approaches covered") == "2/3"
    assert kpi("exploratory", "Regression tests added") == "1"
    coverage = next(b for b in blocks["exploratory"] if b.get("name") == "exploratory-coverage")
    assert coverage["table"]["rows"][:2] == [["Approaches (charters) finished", 2, 3], ["Target areas explored", 2, 3]]
    assert kpi("regression", "Test executions") == "2"
    assert kpi("regression", "Pass rate (verified)") == "100.0%"
    assert kpi("regression", "Bug coverage") == "1/1"
    # the defect was fixed: its regression test failed, then passed
    assert kpi("defects", "Fixed and verified") == "1" and kpi("defects", "Open") == "0"
    verdict = next(b for b in blocks["defects"] if b["type"] == "verdict")
    assert verdict["label"] == "Practice target" and "No release decision" in verdict["text"]  # two versions are tested
    gates = next(b for b in blocks["defects"] if b["type"] == "table" and b["caption"] == "Quality gates")
    assert len(gates["rows"]) == 8
    record = next(b for b in blocks["defects"] if b["type"] == "record")
    fields = dict(record["fields"])
    assert record["title"] == "DEF-0000ABCD: Cart total is negative"
    assert fields["Severity"] == "High" and fields["Status"].startswith("Fixed")
    assert "Recalculate" in fields["Recommendation"] and fields["Expected result"] and fields["Actual result"] == "Total was -£5.00"
    # scenarios show steps with expected and actual results
    script = next(b for b in blocks["scenarios"] if b["type"] == "record")
    assert script["steps"]["columns"][3:5] == ["Expected result", "Actual result"]
    assert script["steps"]["rows"][0][1] == 'Enter "-1" in the "Quantity" spinbutton'
    assert script["steps"]["rows"][-1][5].startswith("As expected")  # the final check passed at the latest regression run


def test_markdown_reports_charts_and_history_for_github(runs: Path, tmp_path: Path) -> None:
    pack = tmp_path / "pack" / "found" / "demo-shop"
    pack.mkdir(parents=True)
    (pack / "test_fp_0000abcd.py").write_text("def test_fp_0000abcd(): ...\n", encoding="utf-8")
    report = build_reports(load_history([runs]), CHARTERS, [])
    out = tmp_path / "reports"
    write_markdown(report, out, tmp_path / "pack")
    for name in FILES.values():
        text = (out / name).read_text(encoding="utf-8")
        assert text.startswith("# ") and "<picture>" in text and "<details><summary>Data:" in text
    defects = (out / "defect-and-qa-summary.md").read_text(encoding="utf-8")
    assert "evidence/fp-0000abcd.png" in defects and (out / "evidence" / "fp-0000abcd.png").is_file()
    assert "(scripts/test_fp_0000abcd.py)" in (out / "test-scripts-and-scenarios.md").read_text(encoding="utf-8")
    assert (out / "scripts" / "test_fp_0000abcd.py").is_file()
    assert "QA verdict" in (out / "README.md").read_text(encoding="utf-8")
    svgs = list((out / "charts").glob("*.svg"))
    assert len(svgs) == 2 * len(chart_blocks(report))
    for svg in svgs:
        root = ET.fromstring(svg.read_text(encoding="utf-8"))  # noqa: S314 - our own SVG; checks it is well-formed
        assert root.get("role") == "img" and root.find("{http://www.w3.org/2000/svg}title") is not None


def test_html_report_pages_in_the_qa_reports_layout(runs: Path, tmp_path: Path) -> None:
    pack = tmp_path / "pack" / "found" / "demo-shop"
    pack.mkdir(parents=True)
    (pack / "test_fp_0000abcd.py").write_text("def test_fp_0000abcd(): ...\n", encoding="utf-8")
    report = build_reports(load_history([runs]), CHARTERS, [])
    out = tmp_path / "reports"
    write_markdown(report, out, tmp_path / "pack")
    written = write_site(report, out, back_link="/#/new", links={"Allure report": "../builds/latest/index.html"})
    assert {f.name for f in written} == {"qa-reports.css", "index.html", *PAGES.values()}
    index = (out / "index.html").read_text(encoding="utf-8")
    assert all(f'href="{page}"' in index for page in PAGES.values())
    assert "QA verdict" in index and "../builds/latest/index.html" in index and 'href="/#/new"' in index
    for page in [out / "index.html", *(out / p for p in PAGES.values())]:
        html = page.read_text(encoding="utf-8")
        # no inline styles or scripts: the pages run under the app's Content-Security-Policy
        assert "style=" not in html and "<style" not in html and "<script" not in html, page.name
        assert html.count("<h1>") == 1 and 'href="qa-reports.css"' in html
        for chart in re.findall(r'src="(charts/[^"]+)"', html):
            assert (out / chart).is_file(), chart
    # the same header links as the app's own pages; none on GitHub Pages, where there is no app to open
    app_page = (Path(__file__).parents[2] / "web" / "public" / "index.html").read_text(encoding="utf-8")
    app_nav = [(h if h.startswith("/") else f"/{h}", t) for h, t in re.findall(r'<li><a href="([^"]+)"[^>]*>([^<]+)</a>', app_page)]
    assert app_nav == APP_LINKS and all(f'<a href="{h}"' in index for h, _ in APP_LINKS)
    write_site(report, tmp_path / "github")
    assert "/#/" not in (tmp_path / "github" / "index.html").read_text(encoding="utf-8")
    defects = (out / PAGES["defects"]).read_text(encoding="utf-8")
    assert 'id="def-0000abcd"' in defects.lower() and 'class="badge sev-High"' in defects
    assert 'src="evidence/fp-0000abcd.png"' in defects and "Acceptance criteria for closure" in defects
    scenarios = (out / PAGES["scenarios"]).read_text(encoding="utf-8")
    assert (
        "Test steps and expected results" in scenarios
        and "Playwright code run for each step" in scenarios
        and "<b>Actual result:</b>" in scenarios
    )
    assert 'href="scripts/test_fp_0000abcd.py"' in (out / PAGES["regression"]).read_text(encoding="utf-8")


def test_history_keeps_older_runs_and_charts_draw_with_no_data(runs: Path) -> None:
    previous = load_history([runs])
    previous["explorations"][0]["id"] = "older"
    merged = load_history([runs], previous)
    assert {r["id"] for r in merged["explorations"]} == {"older", "e1", "e2"}
    empty = build_reports({"explorations": [], "regressions": []}, CHARTERS, [])
    for block in chart_blocks(empty):
        for theme in ("light", "dark"):
            ET.fromstring(render_chart(block, theme))  # noqa: S314 - our own SVG
    assert "No data yet" in charts.hbars("light", "t", "d", [])


def test_steps_are_described_in_plain_words() -> None:
    assert (
        describe_step({"action": {"type": "click"}, "code": 'page.get_by_role("button", name="Add to cart").click()'})
        == 'Click the "Add to cart" button'
    )
    assert describe_step({"action": {"type": "goto", "path": "/cart"}, "code": ""}) == "Go to /cart"
    assert describe_step({"action": {"type": "back"}, "code": ""}) == "Go back to the previous page"


def test_a_target_is_named_once_when_a_run_covers_several() -> None:
    both = {"tests": [{"id": "found/demo-shop/test_a.py"}, {"id": "found/shopify-store/test_b.py"}]}
    names = all_targets([{"target": "demo-shop"}, both, {"target": "shopify-store"}])
    assert len(names) == 2 and all(", " not in n for n in names)


def test_each_target_has_its_own_reports(runs: Path, tmp_path: Path) -> None:
    history = load_history([runs])
    # a run of both packs, and an exploration of the other target
    both = json.loads(json.dumps(history["regressions"][-1])) | {
        "id": "both",
        "packVersions": {"demo-shop": "1.0.0", "shopify-store": "3.0.0"},
    }
    other = both["tests"][0] | {
        "id": "found/shopify-store/test_fp_0000beef.py::test_fp_0000beef",
        "file": "found/shopify-store/test_fp_0000beef.py",
        "fingerprint": "fp-0000beef",
        "outcome": "failed",
    }
    both["tests"].append(other)
    history["regressions"].append(both)
    store_run = json.dumps(history["explorations"][-1]).replace("demo-shop", "shopify-store")
    history["explorations"].append(json.loads(store_run) | {"id": "e9"})
    names = {"demo-shop": "Demo Shop", "shopify-store": "Shopify QA store", "third": "Not run"}
    reports = build_target_reports(history, CHARTERS, [], {}, names, {})
    assert list(reports) == ["demo-shop", "shopify-store"]
    assert [r["sources"] for r in reports.values()] == [{"explorations": 2, "regressions": 3}, {"explorations": 1, "regressions": 1}]
    rows = next(b for b in reports["shopify-store"]["reports"]["regression"] if b.get("caption") == "Every regression run")["rows"]
    assert [r[2:7] for r in rows] == [["Shopify QA store · shopify-store", "3.0.0", 1, 0, 1]]  # only its own test is counted
    assert "demo-shop" not in json.dumps(reports["shopify-store"], default=str) and "shopify-store" not in json.dumps(
        reports["demo-shop"], default=str
    )

    out = tmp_path / "out"
    write_target_reports(reports, out, names, back_link="/#/new")
    index = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="demo-shop/index.html"' in index and 'href="shopify-store/4-defect-and-qa-summary.html"' in index
    # the Target box: every configured target, the first chosen
    assert re.findall(r'<input type="radio" name="target" id="target-([a-z-]+)"[^>]*?( checked)?>', index) == [
        ("demo-shop", " checked"),
        ("shopify-store", ""),
        ("third", ""),
    ]
    assert all(f"#target-{t}:checked) .for-{t}" in (out / "qa-reports.css").read_text(encoding="utf-8") for t in names)
    assert "2 exploration runs, 3 regression runs" in index and "1 exploration run, 1 regression run" in index
    assert "Not run" in index and not (out / "third").exists()
    page = (out / "shopify-store" / PAGES["defects"]).read_text(encoding="utf-8")
    assert '<a href="../index.html">All targets</a>' in page and "demo-shop" not in page  # back to every target, no link to another
    assert "(shopify-store/defect-and-qa-summary.md)" in (out / "README.md").read_text(encoding="utf-8")


STORE = "shopify-store"


def store_report(explorations: list[dict[str, Any]], outcomes: list[tuple[str, str]], areas: list[str] | None = None) -> dict[str, Any]:
    """Reports for the store from raw runs and (started, outcome) regression runs of its one bug."""
    raw = json.loads(json.dumps(explorations).replace("demo-shop", STORE))
    regs = json.loads(json.dumps([regression(f"r{i}", at, o) for i, (at, o) in enumerate(outcomes)]).replace("demo-shop", STORE))
    history = {"explorations": [compact_exploration(r) for r in raw], "regressions": [compact_regression(r) for r in regs]}
    return build_reports(history, CHARTERS, [], {STORE: areas or ["cart", "accessibility"]})["reports"]


def figures(blocks: list[dict[str, Any]]) -> dict[str, str]:
    return {i["label"]: i["value"] for b in blocks if b["type"] == "kpis" for i in b["items"]}


def verdict_of(report: dict[str, Any]) -> dict[str, Any]:
    return next(b for b in report["defects"] if b["type"] == "verdict")


def fields_of(report: dict[str, Any]) -> dict[str, Any]:
    return dict(next(b for b in report["defects"] if b["type"] == "record")["fields"])


def test_a_session_that_did_not_finish_is_never_a_pass() -> None:
    run = exploration("e1", "2026-12-01T10:00:00Z", bug=False)
    run["sessions"][0] |= {"status": "stuck", "stopReason": "5 actions in a row could not be done."}
    report = store_report([run], [])
    kpi = figures(report["exploratory"])
    assert (kpi["Sessions finished"], kpi["Passed"], kpi["Incomplete"], kpi["Failed"]) == ("1/2", "1", "1", "0")
    assert kpi["Approaches covered"] == "1/2"  # of those that apply to the store: "never" needs the search area
    assert figures(report["scenarios"])["Incomplete"] == "1"
    assert any(b["type"] == "note" and "1 of 2 session(s) did not finish" in b["text"] for b in report["exploratory"])
    # no defects are open, but the target is not simply "Ready"
    assert verdict_of(report)["label"] == "Ready with risks"
    run["sessions"][1] |= {"status": "blocked-captcha"}
    assert verdict_of(store_report([run], []))["label"] == "Not enough evidence"


@pytest.mark.parametrize(
    ("outcomes", "status", "reproduced"),
    [
        ([], "Open (not re-tested yet)", "Not confirmed yet"),
        ([("2026-12-02T10:00:00Z", "failed")], "Open (regression test still fails)", "in 1 of 1 run(s)"),
        (
            [("2026-12-02T10:00:00Z", "failed"), ("2026-12-03T10:00:00Z", "passed")],
            "Fixed (verified by regression test)",
            "in 1 of 2 run(s)",
        ),
        ([("2026-12-02T10:00:00Z", "passed")], "Open (its test has never reproduced it)", "in 0 of 1 run(s)"),
        (
            [("2026-11-30T09:00:00Z", "failed"), ("2026-11-30T10:00:00Z", "passed")],
            "Open (found again after its test passed)",
            "in 1 of 2 run(s)",
        ),
    ],
)
def test_a_defect_is_fixed_only_when_the_runs_show_it(outcomes: list[tuple[str, str]], status: str, reproduced: str) -> None:
    report = store_report([exploration("e1", "2026-12-01T10:00:00Z", bug=True)], outcomes)
    fields = fields_of(report)
    assert fields["Status"] == status and reproduced in fields["Reproducibility"] and "Found in 1 of 1" in fields["Reproducibility"]
    assert verdict_of(report)["label"] == ("Ready" if status.startswith("Fixed") else "Not ready to release")


def test_the_advice_fits_the_evidence_and_is_not_called_an_investigation() -> None:
    run = exploration("e1", "2026-12-01T10:00:00Z", bug=True)
    run["findings"][0] |= {"oracle": "http-5xx", "title": "Server error 503 on GET /checkout", "steps": []}
    fields = fields_of(store_report([run], []))
    assert "no input entered" in fields["Possible cause"] and "not the result of an investigation" in fields["Possible cause"]
    assert not any("boundary" in str(v) or "4xx" in str(v) for v in fields.values())


def test_the_platforms_own_script_errors_are_observations_not_defects() -> None:
    run = exploration("e1", "2026-12-01T10:00:00Z", bug=True)
    run["findings"][0] |= {
        "oracle": "console-errors",
        "detail": "Failed to fetch at https://x.myshopify.com/cdn/wpm/b1.js:1:9 at https://shopify-assets.shopifycdn.com/a.js:2:1",
    }
    report = store_report([run], [("2026-12-02T10:00:00Z", "failed")])
    assert figures(report["defects"])["Defects raised"] == "0" and figures(report["exploratory"])["Failed"] == "0"
    assert any(
        "1 console error(s) came only from Shopify's own scripts" in i for b in report["defects"] if b["type"] == "list" for i in b["items"]
    )
    # an error that involves the store's own theme script stays a defect
    run["findings"][0]["detail"] += " at https://x.myshopify.com/cdn/shop/t/1/assets/theme.js:3:4"
    assert figures(store_report([run], [])["defects"])["Defects raised"] == "1"


def test_a_run_is_credited_to_an_ai_only_for_the_steps_it_did() -> None:
    from exploratest.reports import compact_exploration, explored_by

    def ran(by: list[str]) -> str:
        run = {**exploration("e", "2026-12-01T10:00:00Z", bug=False), "decider": "claude"}
        steps = [{**step(n), "evaluation": {**step(n)["evaluation"], "by": b}} for n, b in enumerate(by, 1)]
        run["sessions"] = [{"charterId": "cart", "status": "completed", "steps": steps}]
        return explored_by(compact_exploration(run))

    assert ran(["ai", "ai"]) == "Claude"
    assert ran(["ai", "rules", "rules"]) == "Claude (1 of 3 steps) and offline rules"
    assert ran(["rules", "rules"]) == "Offline rules (Claude was not available)"  # no credit, or no connection
    assert ran([]) == "Nobody: no session could start"
    assert explored_by(compact_exploration(exploration("e", "2026-12-01T10:00:00Z", bug=False))) == "Offline rules"


def test_a_target_that_runs_often_does_not_push_out_the_others() -> None:
    from exploratest.reports import HISTORY_LIMIT, compact_exploration, load_history

    bank = compact_exploration({**exploration("bank", "2026-01-01T00:00:00Z", bug=False), "target": "parabank"})
    shop = [compact_exploration(exploration(f"s{n}", f"2026-02-01T00:{n:02d}:00Z", bug=False)) for n in range(HISTORY_LIMIT + 5)]
    kept = [r["id"] for r in load_history([], {"explorations": [*shop, bank], "regressions": []})["explorations"]]
    assert kept[0] == "bank" and len(kept) == HISTORY_LIMIT + 1 and kept[-1] == f"s{HISTORY_LIMIT + 4}" and "s4" not in kept
