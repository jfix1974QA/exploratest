"""
QA reports built from finished runs:

1. Exploratory automation execution report: execution, pass/fail statistics, coverage, and the regression tests
   each run added to the pack.
2. Regression automation execution report: execution, pass/fail statistics and coverage.
3. Test scripts and scenarios: actual test steps with expected and actual results.
4. Defect and QA summary: defects with severity, evidence and recommendations, written to a defect-report
   standard (IEEE 829 / ISTQB fields), and an overall QA verdict.

Each report is a list of blocks (figures, charts with their data, tables, records). The same blocks are written as
Markdown with SVG charts for GitHub (`exploratest report`) and shown on the web app's Reports page.

Runs are read from run folders (run.json for explorations, regression.json for regression runs). A compact copy of
each run is kept in <out>/data/history.json, so the GitHub reports keep their trends across CI builds.
"""

from __future__ import annotations

import json
import re
import shutil
from collections import Counter
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from . import charts
from .charts import Series

REPORTS = {
    "exploratory": "Exploratory automation execution report",
    "regression": "Regression automation execution report",
    "scenarios": "Test scripts and scenarios",
    "defects": "Defect and QA summary",
}
FILES = {
    "exploratory": "exploratory-execution-report.md",
    "regression": "regression-execution-report.md",
    "scenarios": "test-scripts-and-scenarios.md",
    "defects": "defect-and-qa-summary.md",
}
HISTORY_LIMIT = 50
SEVERITIES = ["sev-critical", "sev-high", "sev-medium", "sev-low"]
SEVERITY_NAME = {"sev-critical": "Critical", "sev-high": "High", "sev-medium": "Medium", "sev-low": "Low"}
PRIORITY = {
    "sev-critical": "P1 (fix now)",
    "sev-high": "P2 (fix before release)",
    "sev-medium": "P3 (fix soon)",
    "sev-low": "P4 (fix when convenient)",
}
CHECK_NAME = {
    "page-errors": "Page errors",
    "console-errors": "Console errors",
    "http-5xx": "Server errors (HTTP 5xx)",
    "broken-links": "Broken links",
    "accessibility": "Accessibility (axe)",
    "cart-math": "Cart maths",
    "ai-judge": "AI judgement",
}
EXPECTED = {
    "page-errors": "The page runs without uncaught JavaScript errors.",
    "console-errors": "Nothing is logged as an error in the browser console.",
    "http-5xx": "The server handles every request without a 5xx error.",
    "broken-links": "Every link leads to a page that exists.",
    "accessibility": "The page meets WCAG 2.2 AA: axe finds no violations.",
    "cart-math": "Cart totals are consistent: lines add up to the subtotal, discounts never make a total negative, an empty cart totals zero.",
}
RECOMMEND = {
    "page-errors": "Fix the script error at its source (see the stack in the details), add a guard for the missing data, and add a front-end error monitor so similar errors are reported from production.",
    "console-errors": "Find the failing call in the console message, fix it, and treat console errors as test failures in CI so they cannot return unnoticed.",
    "http-5xx": "Validate this input on the server and return a 4xx with a clear message instead of failing; add a server-side test for the boundary value that caused it, and check the server logs for the stack trace.",
    "broken-links": "Point the link at a page that exists or restore the missing page (with a redirect if it moved); add a link check to CI.",
    "accessibility": "Fix the element named in the axe rule (for example, give the input a visible label tied to it with <label for>), then re-test with a screen reader; add axe checks to component tests.",
    "cart-math": "Recalculate discounts and totals on the server whenever the cart changes, never trust a stale discount, and add unit tests for the invariants (empty cart = 0, total never negative).",
    "ai-judge": "A tester should first confirm this AI-judged behaviour is a real defect and agree the expected behaviour; if confirmed, fix it and add a deterministic check so a regression test can guard it.",
}
VERDICT_NAME = {"as-expected": "As expected", "unexpected": "Unexpected", "unclear": "Unclear"}


def _ts(iso: str | None) -> datetime:
    try:
        return datetime.fromisoformat((iso or "").replace("Z", "+00:00"))
    except ValueError:
        return datetime.fromtimestamp(0, UTC)


def _date(iso: str | None) -> str:
    return _ts(iso).strftime("%d %b %Y %H:%M") if iso else "—"


def _path(url: str) -> str:
    m = re.match(r"^[a-z]+://[^/]+(/[^?#]*)?", url or "")
    return (m.group(1) or "/") if m else url


def describe_step(step: dict[str, Any]) -> str:
    """A test step in plain words, from its action and Playwright code."""
    a = step.get("action", {})
    kind = a.get("type")
    roles = re.findall(r'get_by_role\("(\w+)"(?:, name="((?:[^"\\]|\\.)*)")?', step.get("code", ""))
    role, name = roles[-1] if roles else ("element", "")
    named = f'the "{name}" {role}' if name else f"the {role}"
    if kind == "click":
        return f"Click {named}"
    if kind == "fill":
        if not roles:
            field = re.search(r'\[name=\\?"([^"\\]+)', step.get("code", ""))
            named = f'the "{field.group(1)}" field' if field else "the field"
        return f'Enter "{a.get("value", "")}" in {named}'
    if kind == "goto":
        return f"Go to {a.get('path', '/')}"
    if kind == "back":
        return "Go back to the previous page"
    return kind or "Step"


def _compact_step(step: dict[str, Any]) -> dict[str, Any]:
    ev = step.get("evaluation") or {}
    return {
        "index": step.get("index"),
        "description": describe_step(step),
        "code": step.get("code", ""),
        "expected": (step.get("action") or {}).get("expected") or "",
        "actual": ev.get("actual") or ("Done" if step.get("ok", True) else f"Failed: {step.get('error')}"),
        "verdict": ev.get("verdict") or "",
        "judgedBy": ev.get("by") or "",
        "ok": step.get("ok", True),
        "page": _path(step.get("urlBefore", "")),
    }


# ── reading runs ──────────────────────────────────────────────────────────────────────────────────────────────────


def _run_folders(paths: list[Path]) -> list[Path]:
    out: list[Path] = []
    for p in paths:
        if not p.is_dir():
            continue
        if (p / "run.json").is_file() or (p / "regression.json").is_file():
            out.append(p)
        else:
            out += [d for d in sorted(p.iterdir()) if d.is_dir() and ((d / "run.json").is_file() or (d / "regression.json").is_file())]
    return out


def compact_exploration(run: dict[str, Any], run_dir: Path | None = None) -> dict[str, Any]:
    sessions = []
    for s in run.get("sessions", []):
        steps = s.get("steps", [])
        verdicts = Counter((st.get("evaluation") or {}).get("verdict") or "not evaluated" for st in steps)
        sessions.append(
            {
                "charterId": s.get("charterId"),
                "status": s.get("status"),
                "stopReason": s.get("stopReason") or s.get("error") or "",
                "durationMs": s.get("durationMs", 0),
                "steps": len(steps),
                "failedActions": sum(1 for st in steps if not st.get("ok", True)),
                "verdicts": dict(verdicts),
                "pages": sorted({_path(st.get("urlAfter", "")) for st in steps}),
                "stepDetail": [_compact_step(st) for st in steps[:25]],
            }
        )
    findings = []
    for f in run.get("findings", []):
        findings.append(
            {
                **{
                    k: f.get(k) for k in ("fingerprint", "oracle", "rule", "severity", "title", "detail", "url", "charterId", "occurrences")
                },
                "deterministic": f.get("deterministic", True),
                "steps": [_compact_step(st) for st in f.get("steps", [])],
                "screenshot": f.get("screenshot"),
                "trace": f.get("trace"),
            }
        )
    return {
        "kind": "explore",
        "id": run.get("id") or (run_dir.name if run_dir else "exploration"),
        "target": run.get("target"),
        "mode": run.get("mode"),
        "decider": run.get("decider"),
        "seed": run.get("seed"),
        "startedAt": run.get("startedAt"),
        "finishedAt": run.get("finishedAt"),
        "sessions": sessions,
        "findings": findings,
        "regressionTests": run.get("regressionTests", []),
        "dir": str(run_dir) if run_dir else None,
    }


def compact_regression(result: dict[str, Any], run_dir: Path | None = None) -> dict[str, Any]:
    meta: dict[str, Any] = {}
    if run_dir and (run_dir / "meta.json").is_file():
        meta = json.loads((run_dir / "meta.json").read_text(encoding="utf-8"))
    return {
        "kind": "regression",
        "id": result.get("id") or meta.get("id") or (run_dir.name if run_dir else "regression"),
        "startedAt": result.get("startedAt") or meta.get("startedAt"),
        "finishedAt": result.get("finishedAt") or meta.get("finishedAt"),
        "summary": result.get("summary", {}),
        "tests": [
            {k: t.get(k) for k in ("id", "title", "file", "fingerprint", "outcome", "durationMs", "error")} for t in result.get("tests", [])
        ],
    }


def load_history(paths: list[Path], previous: dict[str, Any] | None = None) -> dict[str, Any]:
    """Every run found in the folders, merged with an earlier history by run id; the newest HISTORY_LIMIT of each kind."""
    runs: dict[str, dict[str, Any]] = {}
    for r in (previous or {}).get("explorations", []) + (previous or {}).get("regressions", []):
        runs[f"{r['kind']}:{r['id']}"] = r
    for d in _run_folders(paths):
        if (d / "run.json").is_file():
            r = compact_exploration(json.loads((d / "run.json").read_text(encoding="utf-8")), d)
        else:
            r = compact_regression(json.loads((d / "regression.json").read_text(encoding="utf-8")), d)
        runs[f"{r['kind']}:{r['id']}"] = r

    def newest(kind: str) -> list[dict[str, Any]]:
        return sorted((r for r in runs.values() if r["kind"] == kind), key=lambda r: _ts(r.get("startedAt")))[-HISTORY_LIMIT:]

    return {"version": 1, "explorations": newest("explore"), "regressions": newest("regression")}


# ── building the reports ──────────────────────────────────────────────────────────────────────────────────────────


def _chart(name: str, kind: str, title: str, desc: str, columns: list[str], data: list[list[Any]], **args: Any) -> dict[str, Any]:
    return {
        "type": "chart",
        "name": name,
        "kind": kind,
        "title": title,
        "desc": desc,
        "args": args,
        "table": {"columns": columns, "rows": data},
    }


def _table(caption: str, columns: list[str], rows: list[list[Any]]) -> dict[str, Any]:
    return {"type": "table", "caption": caption, "columns": columns, "rows": rows}


def _h(text: str, level: int = 2) -> dict[str, Any]:
    return {"type": "heading", "text": text, "level": level}


def _p(text: str) -> dict[str, Any]:
    return {"type": "text", "text": text}


def _kpis(*items: tuple[str, Any, str]) -> dict[str, Any]:
    return {"type": "kpis", "items": [{"label": label, "value": str(v), "note": note} for label, v, note in items]}


def _run_link(run_id: str) -> dict[str, str]:
    return {"text": run_id, "run": run_id}


def _labels(runs: list[dict[str, Any]]) -> list[str]:
    return [f"Run {i + 1}" for i in range(len(runs))]


def _defects(history: dict[str, Any], catalog: Mapping[str, dict[str, Any]], pack: Mapping[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Defects from every exploration run, merged by fingerprint, with their latest regression result."""
    by_fp: dict[str, dict[str, Any]] = {}
    for run in history["explorations"]:
        for f in run["findings"]:
            d = by_fp.get(f["fingerprint"])
            if d is None:
                d = by_fp[f["fingerprint"]] = {
                    **f,
                    "target": run["target"],
                    "firstSeenRun": run["id"],
                    "firstSeenAt": run["startedAt"],
                    "runDir": run.get("dir"),
                    "timesSeen": 0,
                }
            d["timesSeen"] += 1
            d["lastSeenRun"], d["lastSeenAt"] = run["id"], run["startedAt"]
    results: dict[str, list[tuple[str, str, str]]] = {}
    for run in history["regressions"]:
        for t in run["tests"]:
            if t.get("fingerprint"):
                results.setdefault(t["fingerprint"], []).append((run["startedAt"], t["outcome"], run["id"]))
    for fp, d in by_fp.items():
        d["regressionResults"] = results.get(fp, [])
        latest = d["regressionResults"][-1][1] if d["regressionResults"] else None
        test = pack.get(fp)
        d["regressionTest"] = (
            test["file"]
            if test
            else next((t["file"] for r in history["explorations"] for t in r["regressionTests"] if t["fingerprint"] == fp), None)
        )
        if not d["deterministic"]:
            d["status"] = "Needs review"
        elif latest == "passed":
            d["status"] = "Fixed (verified by regression test)"
        elif latest == "failed":
            d["status"] = "Open (regression test still fails)"
        else:
            d["status"] = "Open (not re-tested yet)"
        d["area"] = catalog.get(d.get("charterId") or "", {}).get("area", "—")
        d["id"] = "DEF-" + fp.removeprefix("fp-").upper()
    return sorted(
        by_fp.values(), key=lambda d: (SEVERITIES.index(d["severity"]) if d["severity"] in SEVERITIES else 9, d["firstSeenAt"] or "")
    )


def build_reports(
    history: dict[str, Any],
    catalog: list[dict[str, Any]],
    pack_tests: list[dict[str, Any]],
    target_areas: Mapping[str, list[str]] | None = None,
) -> dict[str, Any]:
    """The four reports, as titled lists of blocks. catalog: charters (id, title, area); pack_tests: the regression pack now."""
    charters = {c["id"]: c for c in catalog}
    pack = {t["fingerprint"]: t for t in pack_tests if t.get("fingerprint")}
    explorations, regressions = history["explorations"], history["regressions"]
    defects = _defects(history, charters, pack)
    generated = datetime.now(UTC).isoformat(timespec="seconds")
    return {
        "generatedAt": generated,
        "sources": {"explorations": len(explorations), "regressions": len(regressions)},
        "reports": {
            "exploratory": _exploratory(explorations, charters, target_areas or {}),
            "regression": _regression(regressions, defects, pack_tests),
            "scenarios": _scenarios(explorations, regressions, defects, charters),
            "defects": _defect_summary(defects, explorations, regressions, charters),
        },
    }


def _exploratory(
    runs: list[dict[str, Any]], charters: Mapping[str, dict[str, Any]], target_areas: Mapping[str, list[str]]
) -> list[dict[str, Any]]:
    sessions = [s for r in runs for s in r["sessions"]]

    def outcome(s: dict[str, Any], run: dict[str, Any]) -> str:
        if s["status"] == "error":
            return "error"
        return "failed" if any(f["charterId"] == s["charterId"] for f in run["findings"]) else "passed"

    per_run = [Counter(outcome(s, r) for s in r["sessions"]) for r in runs]
    passed, failed, errors = (sum(c[k] for c in per_run) for k in ("passed", "failed", "error"))
    steps = sum(s["steps"] for s in sessions)
    bugs = {f["fingerprint"] for r in runs for f in r["findings"]}
    added = [(r, t) for r in runs for t in r["regressionTests"] if t.get("status") == "created"]
    ran = Counter(s["charterId"] for s in sessions)
    targets = sorted({r["target"] for r in runs})
    areas_all = sorted({a for t in targets for a in target_areas.get(t, [])})
    areas_run = sorted({charters[c]["area"] for c in ran if c in charters})
    pages = sorted({p for s in sessions for p in s["pages"]})
    verdicts: Counter[str] = Counter()
    for s in sessions:
        verdicts.update(s["verdicts"])
    labels = _labels(runs)

    blocks: list[dict[str, Any]] = [
        _p(
            "Execution of the AI exploratory testing sessions: one session per charter (exploratory testing approach) in each run. "
            "A session passes when it completes without finding a bug and fails when it finds one or more. Each step of a session "
            "is judged by comparing the actual behaviour with the expected behaviour."
        ),
        _kpis(
            ("Exploration runs", len(runs), ", ".join(targets) or "none yet"),
            ("Sessions executed", len(sessions), f"{passed} passed · {failed} failed · {errors} errors"),
            ("Session pass rate", f"{passed / len(sessions):.0%}" if sessions else "—", "sessions with no bug found"),
            ("Test steps executed", steps, f"{verdicts['unexpected']} unexpected results"),
            ("Unique bugs found", len(bugs), "across all runs"),
            ("Added to the regression pack", len(added), "new regression tests"),
        ),
        _h("Pass/fail statistics"),
        _chart(
            "exploratory-sessions",
            "columns",
            "Sessions passed and failed per run",
            "Stacked columns per exploration run: sessions that found no bug (passed), found bugs (failed) or stopped with an error.",
            ["Run", "Run id", "Passed", "Failed", "Error"],
            [
                [labels[i], _run_link(r["id"]), c["passed"], c["failed"], c["error"]]
                for i, (r, c) in enumerate(zip(runs, per_run, strict=True))
            ],
            categories=labels,
            series=[
                Series("Passed", [c["passed"] for c in per_run], "good"),
                Series("Failed (bugs found)", [c["failed"] for c in per_run], "critical"),
                Series("Error", [c["error"] for c in per_run], "neutral"),
            ],
            stacked=True,
        ),
        _chart(
            "exploratory-verdicts",
            "segmented",
            "Test step results: actual compared with expected",
            "How every executed step's actual behaviour compared with its expected behaviour.",
            ["Result", "Steps"],
            [[VERDICT_NAME.get(k, k.capitalize()), v] for k, v in verdicts.items()],
            parts=[
                Series("As expected", [verdicts["as-expected"]], "good"),
                Series("Unexpected", [verdicts["unexpected"]], "critical"),
                Series("Unclear", [verdicts["unclear"]], "warning"),
                Series("Not evaluated", [verdicts["not evaluated"]], "neutral"),
            ],
        ),
        _chart(
            "exploratory-bugs-tests",
            "columns",
            "Bugs found and regression tests added per run",
            "Grouped columns per run: bugs found, and new regression tests added to the pack from them.",
            ["Run", "Run id", "Bugs found", "Regression tests added"],
            [
                [labels[i], _run_link(r["id"]), len(r["findings"]), sum(1 for t in r["regressionTests"] if t.get("status") == "created")]
                for i, r in enumerate(runs)
            ],
            categories=labels,
            series=[
                Series("Bugs found", [len(r["findings"]) for r in runs]),
                Series("Regression tests added", [sum(1 for t in r["regressionTests"] if t.get("status") == "created") for r in runs]),
            ],
        ),
        _h("Test coverage"),
        _p(
            f"Approaches: {len(ran)} of {len(charters)} charters in the catalogue have run. Areas: {len(areas_run)} of {len(areas_all) or len(areas_run)} "
            f"areas of the targets were explored. Pages: {len(pages)} distinct pages were visited."
        ),
        _chart(
            "exploratory-coverage",
            "meters",
            "Exploratory test coverage",
            "Share of the catalogue's approaches, the targets' areas, and the deterministic checks that the runs covered.",
            ["Measure", "Covered", "Total"],
            [
                ["Approaches (charters) run", len(ran), len(charters)],
                ["Target areas explored", len(areas_run), len(areas_all) or len(areas_run)],
            ],
            rows=[
                ("Approaches (charters) run", len(ran), len(charters)),
                ("Target areas explored", len(areas_run), len(areas_all) or len(areas_run)),
            ],
        ),
        _chart(
            "exploratory-approaches",
            "hbars",
            "Sessions run per exploratory approach",
            "How many sessions each approach in the catalogue has run; an approach with 0 has not been covered yet.",
            ["Approach", "Area", "Sessions"],
            [[c["title"], c["area"], ran.get(cid, 0)] for cid, c in charters.items()],
            rows=[(c["title"], ran.get(cid, 0)) for cid, c in charters.items()],
        ),
        _h("Runs"),
        _table(
            "Every exploration run",
            ["Run", "Started", "Target", "Depth", "Decision maker", "Sessions (passed / failed)", "Steps", "Bugs found", "Tests added"],
            [
                [
                    _run_link(r["id"]),
                    _date(r["startedAt"]),
                    r["target"],
                    r["mode"],
                    r["decider"],
                    f"{c['passed']} / {c['failed']}" + (f" ({c['error']} errors)" if c["error"] else ""),
                    sum(s["steps"] for s in r["sessions"]),
                    len(r["findings"]),
                    sum(1 for t in r["regressionTests"] if t.get("status") == "created"),
                ]
                for r, c in zip(runs, per_run, strict=True)
            ],
        ),
        _h("Sessions in the latest run"),
        _table(
            "Each charter session of the latest run, with why it stopped",
            ["Approach", "Result", "Steps", "Unexpected", "Why it stopped", "Duration"],
            [
                [
                    charters.get(s["charterId"], {}).get("title", s["charterId"]),
                    {"passed": "✓ Passed", "failed": "✗ Failed (bugs found)", "error": "! Error"}[outcome(s, runs[-1])],
                    s["steps"],
                    s["verdicts"].get("unexpected", 0),
                    s["stopReason"],
                    f"{round(s['durationMs'] / 1000)} s",
                ]
                for s in (runs[-1]["sessions"] if runs else [])
            ],
        ),
        _h("Tests added to the regression pack, by run"),
        _p(
            "Every deterministic bug a run finds becomes a pytest regression test. A bug found again by a later run keeps its existing test."
        ),
    ]
    for r in runs:
        tests = r["regressionTests"]
        if not tests:
            continue
        blocks.append(
            _table(
                f"Run {r['id']} ({_date(r['startedAt'])})",
                ["Regression test", "Bug", "Added by this run?"],
                [
                    [
                        {"text": t["file"], "file": t["file"]},
                        t["title"],
                        "Yes, new" if t.get("status") == "created" else "No, already in the pack",
                    ]
                    for t in tests
                ],
            )
        )
    if not any(r["regressionTests"] for r in runs):
        blocks.append(_p("No regression tests have been added yet."))
    return blocks


def _regression(runs: list[dict[str, Any]], defects: list[dict[str, Any]], pack_tests: list[dict[str, Any]]) -> list[dict[str, Any]]:
    labels = _labels(runs)
    s = [r["summary"] for r in runs]
    executed = sum(x.get("total", 0) for x in s)
    passed_all = sum(x.get("passed", 0) for x in s)
    latest = s[-1] if s else {}
    rate = [100 * x.get("passed", 0) / x["total"] if x.get("total") else 0 for x in s]
    deterministic = [d for d in defects if d["deterministic"]]
    covered = [d for d in deterministic if d["regressionTest"]]
    by_check: dict[str, list[int]] = {}
    for d in defects:
        row = by_check.setdefault(CHECK_NAME.get(d["oracle"], d["oracle"]), [0, 0])
        row[1] += 1
        row[0] += 1 if d["regressionTest"] else 0
    history: dict[str, list[str]] = {}
    for r in runs:
        for t in r["tests"]:
            history.setdefault(t["id"], []).append(t["outcome"])
    last: dict[str, dict[str, Any]] = {}
    for r in runs:
        for t in r["tests"]:
            last[t["id"]] = {**t, "run": r["id"], "at": r["startedAt"]}
    icon = {"passed": "✓", "failed": "✗", "skipped": "–"}
    return [
        _p(
            "Execution of the regression pack: one pytest + Playwright test for every deterministic bug that exploration found. "
            "A test fails while its bug is present and passes once it is fixed."
        ),
        _kpis(
            ("Regression runs", len(runs), ""),
            ("Test executions", executed, f"{passed_all} passed"),
            (
                "Latest pass rate",
                f"{rate[-1]:.0f}%" if rate else "—",
                f"{latest.get('passed', 0)} of {latest.get('total', 0)} passed" if latest else "",
            ),
            ("Tests in the pack now", len(pack_tests), f"{sum(1 for t in pack_tests if t.get('quarantined'))} quarantined"),
            (
                "Bug coverage",
                f"{len(covered) / len(deterministic):.0%}" if deterministic else "—",
                f"{len(covered)} of {len(deterministic)} deterministic bugs have a test",
            ),
        ),
        _h("Pass/fail statistics"),
        _chart(
            "regression-outcomes",
            "columns",
            "Regression test results per run",
            "Stacked columns per regression run: tests passed, failed, flaky and skipped.",
            ["Run", "Run id", "Passed", "Failed", "Flaky", "Skipped"],
            [
                [labels[i], _run_link(r["id"]), x.get("passed", 0), x.get("failed", 0), x.get("flaky", 0), x.get("skipped", 0)]
                for i, (r, x) in enumerate(zip(runs, s, strict=True))
            ],
            categories=labels,
            series=[
                Series("Passed", [x.get("passed", 0) for x in s], "good"),
                Series("Failed", [x.get("failed", 0) for x in s], "critical"),
                Series("Flaky", [x.get("flaky", 0) for x in s], "warning"),
                Series("Skipped", [x.get("skipped", 0) for x in s], "neutral"),
            ],
            stacked=True,
        ),
        _chart(
            "regression-pass-rate",
            "line",
            "Regression pass rate per run",
            "Percentage of tests that passed in each regression run.",
            ["Run", "Run id", "Pass rate (%)"],
            [[labels[i], _run_link(r["id"]), round(v, 1)] for i, (r, v) in enumerate(zip(runs, rate, strict=True))],
            categories=labels,
            series=[Series("Pass rate", rate)],
            ymax=100,
            unit="%",
        ),
        _h("Test coverage"),
        _p(
            "Coverage is the share of bugs found by exploration that have a regression test guarding them. AI-judged findings need review before they get a test."
        ),
        _chart(
            "regression-coverage",
            "meters",
            "Bugs guarded by a regression test, by check",
            "For each kind of check, how many of the bugs it found have a regression test in the pack.",
            ["Check", "With a regression test", "Bugs found"],
            [[k, v[0], v[1]] for k, v in sorted(by_check.items())],
            rows=[(k, v[0], v[1]) for k, v in sorted(by_check.items())],
        ),
        _h("Runs"),
        _table(
            "Every regression run",
            ["Run", "Started", "Tests", "Passed", "Failed", "Flaky", "Skipped", "Pass rate"],
            [
                [
                    _run_link(r["id"]),
                    _date(r["startedAt"]),
                    x.get("total", 0),
                    x.get("passed", 0),
                    x.get("failed", 0),
                    x.get("flaky", 0),
                    x.get("skipped", 0),
                    f"{v:.0f}%",
                ]
                for r, x, v in zip(runs, s, rate, strict=True)
            ],
        ),
        _h("Tests"),
        _table(
            "Every regression test's latest result and history (oldest first)",
            ["Test", "Bug", "Latest result", "Duration", "History"],
            [
                [
                    {"text": t["file"], "file": t["file"]},
                    re.sub(r"^\[fp-[0-9a-f]{8}\]\s*", "", t["title"]),
                    f"{icon.get(t['outcome'], '')} {t['outcome'].capitalize()}"
                    + (f": {t['error'][:120]}" if t.get("error") and t["outcome"] == "failed" else ""),
                    f"{(t.get('durationMs') or 0) / 1000:.1f} s",
                    " ".join(icon.get(o, "?") for o in history[tid]),
                ]
                for tid, t in sorted(last.items())
            ],
        ),
    ]


def _scenario_rows(steps: list[dict[str, Any]]) -> list[list[Any]]:
    return [
        [
            st["index"],
            st["description"],
            {"text": st["code"], "code": True},
            st["expected"] or "—",
            st["actual"] or "—",
            VERDICT_NAME.get(st["verdict"], "—") + (f" ({st['judgedBy']})" if st.get("judgedBy") else ""),
        ]
        for st in steps
    ]


STEP_COLUMNS = ["#", "Test step", "Playwright code", "Expected result", "Actual result", "Result"]


def _scenarios(
    explorations: list[dict[str, Any]],
    regressions: list[dict[str, Any]],
    defects: list[dict[str, Any]],
    charters: Mapping[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    latest_result: dict[str, tuple[str, str]] = {}
    for r in regressions:
        for t in r["tests"]:
            if t.get("fingerprint"):
                latest_result[t["fingerprint"]] = (t["outcome"], r["id"])
    scripted = [d for d in defects if d["regressionTest"]]
    all_steps = [st for d in scripted for st in d["steps"]]
    latest_sessions: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    for run in explorations:
        for s in run["sessions"]:
            latest_sessions[s["charterId"]] = (run, s)
    all_steps += [st for _, s in latest_sessions.values() for st in s["stepDetail"]]
    v = Counter(st["verdict"] or "not evaluated" for st in all_steps)
    status = Counter(latest_result.get(d["fingerprint"], ("not run", ""))[0] for d in scripted)
    by_check = Counter(CHECK_NAME.get(d["oracle"], d["oracle"]) for d in scripted)
    blocks: list[dict[str, Any]] = [
        _p(
            "The test scripts behind the reports. Regression scenarios are the generated pytest + Playwright tests: each replays the steps "
            "that revealed a bug, then checks the bug is gone. Exploratory scenarios are the charters the AI agent explored, with the steps it "
            "took. Every step shows the expected result and the actual result."
        ),
        _kpis(
            ("Regression scenarios", len(scripted), "one per bug, as a pytest script"),
            ("Exploratory scenarios", len(latest_sessions), "charters with a recorded session"),
            ("Steps shown", len(all_steps), f"{v['as-expected']} as expected · {v['unexpected']} unexpected"),
            ("Regression scenarios passing", f"{status['passed']} of {len(scripted)}", "at their latest run"),
        ),
        _chart(
            "scenarios-results",
            "segmented",
            "Regression scenarios: latest result",
            "How many regression scenarios passed, failed or have not run yet.",
            ["Result", "Scenarios"],
            [["Passed", status["passed"]], ["Failed", status["failed"]], ["Not run yet", status["not run"]]],
            parts=[
                Series("Passed", [status["passed"]], "good"),
                Series("Failed", [status["failed"]], "critical"),
                Series("Not run yet", [status["not run"]], "neutral"),
            ],
        ),
        _chart(
            "scenarios-steps",
            "segmented",
            "Scenario steps: actual compared with expected",
            "For every step listed in this report, whether the actual result matched the expected result.",
            ["Result", "Steps"],
            [[VERDICT_NAME.get(k, k.capitalize()), n] for k, n in v.items()],
            parts=[
                Series("As expected", [v["as-expected"]], "good"),
                Series("Unexpected", [v["unexpected"]], "critical"),
                Series("Unclear", [v["unclear"]], "warning"),
                Series("Not evaluated", [v["not evaluated"]], "neutral"),
            ],
        ),
        _chart(
            "scenarios-by-check",
            "hbars",
            "Regression scenarios by the check that verifies them",
            "How many regression scenarios each kind of check verifies.",
            ["Check", "Scenarios"],
            [[k, n] for k, n in by_check.most_common()],
            rows=by_check.most_common(),
        ),
        _h("Regression test scripts"),
    ]
    for d in scripted:
        outcome, run_id = latest_result.get(d["fingerprint"], ("not run", ""))
        final = {
            "index": len(d["steps"]) + 1,
            "description": f"Check: {CHECK_NAME.get(d['oracle'], d['oracle'])}",
            "code": "(bug_replay checks the page with the oracle that found the bug)",
            "expected": EXPECTED.get(d["oracle"], d["steps"][-1]["expected"] if d["steps"] else ""),
            "actual": {
                "passed": "As expected: the bug is not present.",
                "failed": f"Bug still present: {d['title']}",
                "not run": "Not run yet.",
            }.get(outcome, outcome),
            "verdict": {"passed": "as-expected", "failed": "unexpected"}.get(outcome, ""),
            "judgedBy": "regression run" if run_id else "",
        }
        blocks.append(
            {
                "type": "record",
                "level": 3,
                "title": f"TC-{d['fingerprint'].removeprefix('fp-').upper()}: verify that “{d['title']}” does not come back",
                "fields": [
                    ["Script", {"text": d["regressionTest"], "file": d["regressionTest"]}],
                    ["Target", d["target"]],
                    [
                        "Precondition",
                        f"Start on {_path(d['steps'][0]['page'] if d['steps'] else d['url'])}, signed in to the storefront if it needs a password",
                    ],
                    ["Defect", d["id"]],
                    [
                        "Latest result",
                        {"passed": "✓ Passed", "failed": "✗ Failed", "not run": "Not run yet"}.get(outcome, outcome)
                        + (f" (run {run_id})" if run_id else ""),
                    ],
                ],
                "steps": {"columns": STEP_COLUMNS, "rows": _scenario_rows([*d["steps"], final])},
            }
        )
    if not scripted:
        blocks.append(_p("No regression scripts yet: they are generated from the bugs exploration finds."))
    blocks.append(_h("Exploratory test scenarios"))
    blocks.append(
        _p("The latest session of each charter. Long sessions show their first 25 steps; the session log in the run folder has every step.")
    )
    for cid, (run, s) in latest_sessions.items():
        c = charters.get(cid, {"title": cid, "area": "—", "mission": {}})
        m = c.get("mission", {})
        blocks.append(
            {
                "type": "record",
                "level": 3,
                "title": f"Charter: {c['title']}",
                "fields": [
                    [
                        "Mission",
                        f"Explore {m.get('explore', '?')} with {m.get('with', '?')} to discover {m.get('discover', '?')}." if m else cid,
                    ],
                    ["Technique", c.get("technique", "—")],
                    ["Run", _run_link(run["id"])],
                    ["Steps executed", f"{s['steps']} ({s['verdicts'].get('unexpected', 0)} unexpected)"],
                    ["Stopped because", s["stopReason"] or s["status"]],
                ],
                "steps": {"columns": STEP_COLUMNS, "rows": _scenario_rows(s["stepDetail"])},
            }
        )
    return blocks


def _defect_summary(
    defects: list[dict[str, Any]],
    explorations: list[dict[str, Any]],
    regressions: list[dict[str, Any]],
    charters: Mapping[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    open_ = [d for d in defects if d["status"].startswith("Open")]
    fixed = [d for d in defects if d["status"].startswith("Fixed")]
    review = [d for d in defects if d["status"] == "Needs review"]
    open_severe = [d for d in open_ if d["severity"] in ("sev-critical", "sev-high")]
    sev = Counter(d["severity"] for d in defects)
    by_check = Counter(CHECK_NAME.get(d["oracle"], d["oracle"]) for d in defects)
    if not explorations:
        verdict = "No evidence yet: run an exploration first."
    elif open_severe:
        verdict = f"✗ Not ready to release: {len(open_severe)} open critical or high defect(s)."
    elif open_ or review:
        verdict = (
            f"! Ready with risks: {len(open_)} open defect(s) of medium or low severity and {len(review)} AI-judged finding(s) to review."
        )
    else:
        verdict = "✓ Ready: every defect found has been fixed and verified by its regression test."
    # cumulative found and fixed over the runs, in time order
    events = sorted(
        [(e["startedAt"], "run", e["id"]) for e in explorations + regressions],
        key=lambda x: _ts(x[0]),
    )
    found_by: dict[str, str] = {d["fingerprint"]: d["firstSeenRun"] for d in defects}
    fixed_at: dict[str, str] = {}
    for d in defects:
        for _at, outcome, run_id in d["regressionResults"]:
            if outcome == "passed" and d["fingerprint"] not in fixed_at:
                fixed_at[d["fingerprint"]] = run_id
            elif outcome == "failed":
                fixed_at.pop(d["fingerprint"], None)
    seen_runs: list[str] = []
    found_line, fixed_line = [], []
    for _, _, run_id in events:
        seen_runs.append(run_id)
        found_line.append(sum(1 for r in found_by.values() if r in seen_runs))
        fixed_line.append(sum(1 for r in fixed_at.values() if r in seen_runs))
    labels = [f"Run {i + 1}" for i in range(len(events))]
    never_run = [c["title"] for cid, c in charters.items() if not any(s["charterId"] == cid for r in explorations for s in r["sessions"])]
    flaky = sum(r["summary"].get("flaky", 0) for r in regressions)
    recs = []
    if open_severe:
        recs.append(f"Fix the {len(open_severe)} open critical/high defect(s) before release: {', '.join(d['id'] for d in open_severe)}.")
    if open_:
        recs.append("Re-run the regression pack after each fix: a defect is closed only when its regression test passes.")
    if review:
        recs.append(
            f"Review the {len(review)} AI-judged finding(s): confirm or reject each, and add a deterministic check for confirmed ones."
        )
    if never_run:
        recs.append(
            f"Close the coverage gap: {len(never_run)} approach(es) have never run ({', '.join(never_run[:4])}{'…' if len(never_run) > 4 else ''}). Schedule a full-depth exploration."
        )
    if flaky:
        recs.append(f"Stabilise or quarantine the {flaky} flaky test result(s) so the pack stays a reliable gate.")
    if any(d["oracle"] == "accessibility" for d in defects):
        recs.append("Add accessibility checks (axe) to component tests and include a manual screen-reader pass before release.")
    recs.append(
        "Keep exploration scheduled (for example nightly) so new behaviour is explored as it ships, and the regression pack grows with every bug found."
    )

    blocks: list[dict[str, Any]] = [
        _p(
            "Every defect found by exploration, recorded to a defect-report standard (IEEE 829 / ISTQB): unique ID, summary, severity and priority, "
            "status, environment, steps to reproduce, expected and actual results, evidence and a recommendation. Status comes from the defect's "
            "regression test: it is closed only when that test passes."
        ),
        {"type": "verdict", "text": verdict},
        _kpis(
            ("Defects found", len(defects), f"{sum(1 for d in defects if d['deterministic'])} deterministic · {len(review)} AI-judged"),
            ("Open", len(open_), f"{len(open_severe)} critical or high"),
            ("Fixed and verified", len(fixed), "regression test passes"),
            ("Needs review", len(review), "AI judgements"),
            (
                "Regression coverage",
                f"{sum(1 for d in defects if d['regressionTest']) / len(defects):.0%}" if defects else "—",
                "defects with a regression test",
            ),
        ),
        _h("Defects by severity and status"),
        _chart(
            "defects-severity",
            "hbars",
            "Defects by severity",
            "Number of defects at each severity, from critical to low.",
            ["Severity", "Defects"],
            [[SEVERITY_NAME[k], sev[k]] for k in SEVERITIES],
            rows=[(SEVERITY_NAME[k], sev[k]) for k in SEVERITIES],
        ),
        _chart(
            "defects-status",
            "segmented",
            "Defects by status",
            "How many defects are open, fixed and verified, or waiting for review.",
            ["Status", "Defects"],
            [["Open", len(open_)], ["Fixed and verified", len(fixed)], ["Needs review", len(review)]],
            parts=[
                Series("Open", [len(open_)], "critical"),
                Series("Fixed and verified", [len(fixed)], "good"),
                Series("Needs review", [len(review)], "warning"),
            ],
        ),
        _chart(
            "defects-by-check",
            "hbars",
            "Defects by the check that found them",
            "Number of defects found by each kind of check.",
            ["Check", "Defects"],
            [[k, n] for k, n in by_check.most_common()],
            rows=by_check.most_common(),
        ),
        _chart(
            "defects-trend",
            "line",
            "Defects found and fixed over time",
            "Cumulative defects found, and cumulative defects fixed and verified by a regression test, after each run (explorations and regression runs in time order).",
            ["Run", "Run id", "Found (total)", "Fixed (total)"],
            [[labels[i], _run_link(e[2]), found_line[i], fixed_line[i]] for i, e in enumerate(events)],
            categories=labels,
            series=[Series("Found", [float(x) for x in found_line]), Series("Fixed", [float(x) for x in fixed_line])],
        ),
        _h("Defect register"),
        _table(
            "All defects, most severe first",
            ["ID", "Summary", "Severity", "Priority", "Status", "Area", "Found by", "First found", "Seen"],
            [
                [
                    d["id"],
                    d["title"],
                    SEVERITY_NAME.get(d["severity"], d["severity"]),
                    PRIORITY.get(d["severity"], "—"),
                    d["status"],
                    d["area"],
                    CHECK_NAME.get(d["oracle"], d["oracle"]),
                    _date(d["firstSeenAt"]),
                    f"{d['timesSeen']} run(s)",
                ]
                for d in defects
            ],
        ),
        _h("QA recommendations"),
        {"type": "list", "items": recs},
        _h("Defect reports"),
    ]
    for d in defects:
        last_step = d["steps"][-1] if d["steps"] else None
        expected = EXPECTED.get(d["oracle"]) or (last_step["expected"] if last_step else "")
        blocks.append(
            {
                "type": "record",
                "level": 3,
                "title": f"{d['id']}: {d['title']}",
                "fields": [
                    ["Severity", SEVERITY_NAME.get(d["severity"], d["severity"])],
                    ["Priority (suggested)", PRIORITY.get(d["severity"], "—")],
                    ["Status", d["status"]],
                    ["Component / area", d["area"]],
                    ["Environment", f"Target {d['target']}, page {_path(d['url'])}, Chromium (Playwright)"],
                    [
                        "Detected by",
                        f"{CHECK_NAME.get(d['oracle'], d['oracle'])} ({'deterministic check' if d['deterministic'] else 'AI judgement, needs review'}), charter {d.get('charterId')}",
                    ],
                    ["First found", f"{_date(d['firstSeenAt'])} in run {d['firstSeenRun']}"],
                    ["Last found", f"{_date(d['lastSeenAt'])} in run {d['lastSeenRun']} ({d['timesSeen']} run(s) in total)"],
                    [
                        "Reproducibility",
                        "Always: an automated regression test reproduces it" if d["regressionTest"] else "Not yet automated",
                    ],
                    ["Expected result", expected],
                    ["Actual result", d["detail"].split("\n\n")[0][:600]],
                    ["Regression test", {"text": d["regressionTest"], "file": d["regressionTest"]} if d["regressionTest"] else "None yet"],
                    ["Recommendation", RECOMMEND.get(d["oracle"], RECOMMEND["ai-judge"])],
                ],
                "steps": {
                    "columns": ["#", "Step to reproduce", "Expected result", "Actual result"],
                    "rows": [[st["index"], st["description"], st["expected"] or "—", st["actual"] or "—"] for st in d["steps"]]
                    or [[1, f"Open {_path(d['url'])}", expected, d["title"]]],
                },
                "evidence": {
                    "fingerprint": d["fingerprint"],
                    "run": d["firstSeenRun"],
                    "screenshot": d.get("screenshot"),
                    "trace": d.get("trace"),
                    "dir": d.get("runDir"),
                },
            }
        )
    if not defects:
        blocks.append(_p("No defects found yet."))
    return blocks


# ── charts ────────────────────────────────────────────────────────────────────────────────────────────────────────


def chart_blocks(report: dict[str, Any]) -> list[dict[str, Any]]:
    return [b for blocks in report["reports"].values() for b in blocks if b["type"] == "chart"]


def render_chart(block: dict[str, Any], theme: charts.Theme) -> str:
    a, t, d = block["args"], block["title"], block["desc"]
    if block["kind"] == "columns":
        return charts.columns(theme, t, d, a["categories"], a["series"], a.get("stacked", False))
    if block["kind"] == "line":
        return charts.line(theme, t, d, a["categories"], a["series"], a.get("ymax"), a.get("unit", ""))
    if block["kind"] == "hbars":
        return charts.hbars(theme, t, d, a["rows"])
    if block["kind"] == "meters":
        return charts.meters(theme, t, d, a["rows"])
    return charts.segmented(theme, t, d, a["parts"])


def to_json(report: dict[str, Any]) -> dict[str, Any]:
    """The report without chart drawing arguments (the app fetches the drawn charts)."""

    def clean(b: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in b.items() if k != "args"} if b["type"] == "chart" else b

    return {**report, "reports": {k: [clean(b) for b in blocks] for k, blocks in report["reports"].items()}}


# ── Markdown for GitHub ───────────────────────────────────────────────────────────────────────────────────────────


def _md_escape(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").replace("<", "&lt;").replace(">", "&gt;")


def _md_cell(c: Any, scripts: Mapping[str, str]) -> str:
    if isinstance(c, dict):
        if c.get("file"):
            link = scripts.get(c["file"])
            return f"[`{_md_escape(c['text'])}`]({link})" if link else f"`{_md_escape(c['text'])}`"
        if c.get("code"):
            return f"`{_md_escape(c['text']).replace('`', '')}`"
        return _md_escape(c.get("text", ""))
    return _md_escape(c)


def _md_table(columns: list[str], rows: list[list[Any]], scripts: Mapping[str, str]) -> list[str]:
    out = ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    out += ["| " + " | ".join(_md_cell(c, scripts) for c in r) + " |" for r in rows]
    return out


def _files(value: Any) -> list[str]:
    if isinstance(value, dict):
        return ([value["file"]] if value.get("file") else []) + [f for v in value.values() for f in _files(v)]
    if isinstance(value, list):
        return [f for v in value for f in _files(v)]
    return []


def write_markdown(report: dict[str, Any], out: Path, pack_dir: Path | None = None) -> list[Path]:
    """Writes the four reports, their charts (light and dark SVG), copies of the test scripts and evidence, and an index."""
    out.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(out / "charts", ignore_errors=True)
    (out / "charts").mkdir()
    written: list[Path] = []
    scripts: dict[str, str] = {}
    for rel in sorted(set(_files(report["reports"]))):
        source = pack_dir / rel if pack_dir else None
        target = out / "scripts" / Path(rel).name
        if source and source.is_file():
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(source, target)
            written.append(target)
        if target.is_file():
            scripts[rel] = f"scripts/{target.name}"
    for block in chart_blocks(report):
        for theme in ("light", "dark"):
            f = out / "charts" / f"{block['name']}-{theme}.svg"
            f.write_text(render_chart(block, theme), encoding="utf-8")
            written.append(f)
    generated = _date(report["generatedAt"])
    for key, title in REPORTS.items():
        lines = [
            f"# {title}",
            "",
            f"*Generated by Exploratest on {generated} UTC from {report['sources']['explorations']} exploration run(s) and {report['sources']['regressions']} regression run(s). [All reports](README.md)*",
            "",
        ]
        for b in report["reports"][key]:
            t = b["type"]
            if t == "heading":
                lines += ["#" * b["level"] + " " + b["text"], ""]
            elif t == "text":
                lines += [b["text"], ""]
            elif t == "verdict":
                lines += [f"> **QA verdict:** {b['text']}", ""]
            elif t == "list":
                lines += [f"- {i}" for i in b["items"]] + [""]
            elif t == "kpis":
                lines += ["| " + " | ".join(i["label"] for i in b["items"]) + " |", "|" + "---|" * len(b["items"])]
                lines += [
                    "| "
                    + " | ".join(
                        f"**{_md_escape(i['value'])}**" + (f"<br>{_md_escape(i['note'])}" if i["note"] else "") for i in b["items"]
                    )
                    + " |",
                    "",
                ]
            elif t == "chart":
                alt = _md_escape(f"{b['title']}. {b['desc']}")
                lines += [
                    "<picture>",
                    f'  <source media="(prefers-color-scheme: dark)" srcset="charts/{b["name"]}-dark.svg">',
                    f'  <img src="charts/{b["name"]}-light.svg" alt="{alt}" width="720">',
                    "</picture>",
                    "",
                    f"<details><summary>Data: {_md_escape(b['title'])}</summary>",
                    "",
                    *_md_table(b["table"]["columns"], b["table"]["rows"], scripts),
                    "",
                    "</details>",
                    "",
                ]
            elif t == "table":
                lines += [
                    f"**{_md_escape(b['caption'])}**",
                    "",
                    *(_md_table(b["columns"], b["rows"], scripts) if b["rows"] else ["*None.*"]),
                    "",
                ]
            elif t == "record":
                lines += ["#" * b.get("level", 3) + " " + _md_escape(b["title"]), ""]
                lines += ["| Field | Value |", "|---|---|"] + [f"| **{f}** | {_md_cell(v, scripts)} |" for f, v in b["fields"]] + [""]
                if b.get("steps"):
                    lines += _md_table(b["steps"]["columns"], b["steps"]["rows"], scripts) + [""]
                ev = b.get("evidence")
                if ev:
                    shot = Path(ev["dir"]) / ev["screenshot"] if ev.get("dir") and ev.get("screenshot") else None
                    if shot and shot.is_file():
                        (out / "evidence").mkdir(exist_ok=True)
                        target = out / "evidence" / f"{ev['fingerprint']}.png"
                        shutil.copyfile(shot, target)
                        written.append(target)
                    if (out / "evidence" / f"{ev['fingerprint']}.png").is_file():
                        lines += [
                            "<details><summary>Evidence: screenshot when the defect was found</summary>",
                            "",
                            f'<img src="evidence/{ev["fingerprint"]}.png" alt="Full-page screenshot taken when {_md_escape(b["title"])} was found" width="640">',
                            "",
                            "</details>",
                            "",
                        ]
                    lines += [
                        f"*Further evidence in run `{ev['run']}`: Playwright trace (`{ev.get('trace') or '—'}`), network log (HAR) and session log.*",
                        "",
                    ]
        f = out / FILES[key]
        f.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        written.append(f)

    def kpi(key: str, label: str) -> str:
        for b in report["reports"][key]:
            if b["type"] == "kpis":
                for i in b["items"]:
                    if i["label"] == label:
                        return i["value"]
        return "—"

    verdict = next((b["text"] for b in report["reports"]["defects"] if b["type"] == "verdict"), "")
    index = [
        "# Exploratest QA reports",
        "",
        f"*Generated on {generated} UTC. Regenerate with `uv run exploratest report`; CI regenerates them on every build of `main`. The web app shows the same reports on its Reports page.*",
        "",
        f"> **QA verdict:** {verdict}",
        "",
        "| Report | What it shows | Headline |",
        "|---|---|---|",
        f"| [{REPORTS['exploratory']}]({FILES['exploratory']}) | Execution, pass/fail statistics and coverage of the AI exploratory sessions, and the regression tests each run added | {kpi('exploratory', 'Sessions executed')} sessions, {kpi('exploratory', 'Session pass rate')} passed |",
        f"| [{REPORTS['regression']}]({FILES['regression']}) | Execution, pass/fail statistics and coverage of the regression pack | latest pass rate {kpi('regression', 'Latest pass rate')}, bug coverage {kpi('regression', 'Bug coverage')} |",
        f"| [{REPORTS['scenarios']}]({FILES['scenarios']}) | The test scripts and scenarios, step by step, with expected and actual results | {kpi('scenarios', 'Regression scenarios')} regression and {kpi('scenarios', 'Exploratory scenarios')} exploratory scenarios |",
        f"| [{REPORTS['defects']}]({FILES['defects']}) | Defects with severity, evidence and recommendations, and the QA summary | {kpi('defects', 'Defects found')} defects, {kpi('defects', 'Open')} open |",
        "",
        "Charts follow the reader's light or dark colour scheme. Every chart has its data in a table beneath it.",
        "",
    ]
    (out / "README.md").write_text("\n".join(index), encoding="utf-8")
    written.append(out / "README.md")
    return written


# ── putting it together ───────────────────────────────────────────────────────────────────────────────────────────


def catalog_and_areas(root: Path, env: Mapping[str, str]) -> tuple[list[dict[str, Any]], dict[str, list[str]]]:
    from .config import ConfigError, list_targets, load_catalog, load_profile

    catalog, _ = load_catalog(root)
    charters = [
        {"id": c.id, "title": c.title, "area": c.area, "technique": c.technique, "mission": c.mission.model_dump(by_alias=True)}
        for c in catalog
    ]
    areas: dict[str, list[str]] = {}
    for t in list_targets(root):
        try:
            areas[t] = load_profile(t, root, env).areas
        except ConfigError:
            pass
    return charters, areas


def generate(run_paths: list[Path], out: Path, root: Path, env: Mapping[str, str]) -> tuple[dict[str, Any], list[Path]]:
    """Reads the runs (plus out/data/history.json), writes the reports to out, and returns the report and files written."""
    from .regression import list_regression_tests

    history_file = out / "data" / "history.json"
    previous = json.loads(history_file.read_text(encoding="utf-8")) if history_file.is_file() else None
    history = load_history(run_paths, previous)
    charters, areas = catalog_and_areas(root, env)
    try:
        pack = [t.to_json() for t in list_regression_tests(root, env)]
    except Exception:  # noqa: BLE001 - reports still work without the live pack listing
        pack = []
    report = build_reports(history, charters, pack, areas)
    from .harvest import regression_pack_dir

    written = write_markdown(report, out, regression_pack_dir(root, env))
    history_file.parent.mkdir(parents=True, exist_ok=True)
    portable = {**history, "explorations": [{**r, "dir": None} for r in history["explorations"]]}
    history_file.write_text(json.dumps(portable, indent=1, ensure_ascii=False), encoding="utf-8")
    written.append(history_file)
    return report, written
