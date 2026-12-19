from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import pytest

from exploratest import charts
from exploratest.reports import FILES, build_reports, chart_blocks, describe_step, load_history, render_chart, write_markdown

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
    report = build_reports(history, CHARTERS, [], {"demo-shop": ["cart", "accessibility", "search"]})
    blocks = report["reports"]

    def kpi(key: str, label: str) -> str:
        return next(i["value"] for b in blocks[key] if b["type"] == "kpis" for i in b["items"] if i["label"] == label)

    assert kpi("exploratory", "Sessions executed") == "4"
    assert kpi("exploratory", "Session pass rate") == "75%"  # 1 of 4 sessions found a bug
    assert kpi("exploratory", "Added to the regression pack") == "1"
    coverage = next(b for b in blocks["exploratory"] if b.get("name") == "exploratory-coverage")
    assert coverage["table"]["rows"] == [["Approaches (charters) run", 2, 3], ["Target areas explored", 2, 3]]
    assert kpi("regression", "Latest pass rate") == "100%"
    assert kpi("regression", "Bug coverage") == "100%"
    # the defect was fixed: its regression test failed, then passed
    assert kpi("defects", "Fixed and verified") == "1" and kpi("defects", "Open") == "0"
    verdict = next(b["text"] for b in blocks["defects"] if b["type"] == "verdict")
    assert verdict.startswith("✓ Ready")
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
