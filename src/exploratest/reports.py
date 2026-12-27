"""
QA reports built from finished runs:

1. Exploratory automation execution report: execution, pass/fail statistics, coverage, and the regression tests
   each run added to the pack.
2. Regression automation execution report: execution, pass/fail statistics and coverage.
3. Test scripts and scenarios: actual test steps with expected and actual results.
4. Defect and QA summary: defects with severity, evidence and recommendations, written to a defect-report
   standard (IEEE 829 / ISTQB fields), and an overall QA verdict.

Each report is a list of blocks (figures, charts with their data, tables, records). The same blocks are written as
Markdown with SVG charts for GitHub (`exploratest report`), and as HTML pages (report_site.py) published to GitHub
Pages and served by the web app at /qa-reports/.

Runs are read from run folders (run.json for explorations, regression.json for regression runs). A compact copy of
each run is kept in <out>/data/history.json, so the GitHub reports keep their trends across CI builds.
"""

from __future__ import annotations

import json
import re
import shutil
from collections import Counter
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from . import charts
from .charts import Series
from .config import target_label, target_names, target_of_test
from .oracles import is_platform_noise
from .pack import RETIRE_RULE, PackManifest, read_manifests, retired_in

_TARGET_NAMES: dict[str, str] = {}
"""Target display names for the report being built (set by build_reports)."""


def _target(target: str | None) -> str:
    """A target as every report shows it: "Shopify QA store · shopify-store" or "Demo Shop (local) · demo-shop"."""
    return target_label(target, _TARGET_NAMES)


def _run_target_list(run: Mapping[str, Any]) -> list[str]:
    if run.get("target"):
        return [_target(run["target"])]
    found = sorted({t for t in (target_of_test(x["id"]) for x in run.get("tests", [])) if t})
    return [_target(t) for t in found] or ["Unknown target"]


def run_targets(run: Mapping[str, Any]) -> str:
    """The target(s) of an exploration or regression run, as shown in the reports."""
    return ", ".join(_run_target_list(run))


def all_targets(runs: Iterable[Mapping[str, Any]]) -> list[str]:
    """Every target the runs cover, each named once even when a run covers several."""
    return sorted({t for r in runs for t in _run_target_list(r)})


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
PRACTICE_TARGET = "demo-shop"
"""Explorations run on its version with planted bugs, and regression tests on its fixed version."""
UNFINISHED = ("stuck", "blocked-captcha", "error")
"""How a session ends when it could not go on, rather than using its budget or deciding it was done."""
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
    "bank-math": "Bank maths",
    "ledger": "Financial invariants",
    "ai-judge": "AI judgement",
}
EXPECTED = {
    "page-errors": "The page runs without uncaught JavaScript errors.",
    "console-errors": "Nothing is logged as an error in the browser console.",
    "http-5xx": "The server handles every request without a 5xx error.",
    "broken-links": "Every link leads to a page that exists.",
    "accessibility": "The page meets WCAG 2.2 AA: axe finds no violations.",
    "ledger": "Money rules always hold: debits equal credits, a failed transaction moves nothing, a completed one is in the history, one submission pays once, and balances reconcile.",
    "bank-math": "Money adds up: the total equals the sum of the accounts, every balance is an amount, and only amounts above zero can be moved.",
    "cart-math": "Cart totals are consistent: lines add up to the subtotal, discounts never make a total negative, an empty cart totals zero.",
}
RECOMMEND = {
    "page-errors": "Fix the script error at its source (see the stack in the details), add a guard for the missing data, and add a front-end error monitor so similar errors are reported from production.",
    "console-errors": "Find the failing call in the console message, fix it, and treat console errors as test failures in CI so they cannot return unnoticed.",
    "http-5xx": "Validate this input on the server and return a 4xx with a clear message instead of failing; add a server-side test for the boundary value that caused it, and check the server logs for the stack trace.",
    "http-5xx-page": "Open the page again by hand and re-run the regression test. If the error returns, check the server logs for that time; if it does not, record it as intermittent and watch for it.",
    "broken-links": "Point the link at a page that exists or restore the missing page (with a redirect if it moved); add a link check to CI.",
    "accessibility": "Fix the element named in the axe rule (for example, give the input a visible label tied to it with <label for>), then re-test with a screen reader; add axe checks to component tests.",
    "ledger": "Make each money movement one database transaction that writes both sides and both history lines, or nothing. Give each submission a unique key so a repeat is ignored, and reconcile balances against the history every day.",
    "bank-math": "Check amounts on the server before any money moves (above zero, two decimals, within the limits), and work out totals from the stored transactions.",
    "cart-math": "Recalculate discounts and totals on the server whenever the cart changes, never trust a stale discount, and add unit tests for the invariants (empty cart = 0, total never negative).",
    "ai-judge": "A tester should first confirm this AI-judged behaviour is a real defect and agree the expected behaviour; if confirmed, fix it and add a deterministic check so a regression test can guard it.",
}
VERDICT_NAME = {"as-expected": "As expected", "unexpected": "Unexpected", "unclear": "Unclear"}
IMPACT = {
    "page-errors": "Part of the page stops working: whatever the failing script drives (a button, a form, a price update) does nothing, and shoppers cannot tell why.",
    "console-errors": "Usually invisible to shoppers, but a sign that a request or script is failing; it hides real errors among noise and can precede broken features.",
    "http-5xx-page": "Shoppers cannot open the page while the error lasts. One occurrence does not show whether it is lasting or a brief outage.",
    "http-5xx": "The shopper's action fails with a server error and what they entered is lost. Repeated errors suggest unvalidated input reaching the server, a reliability and security risk.",
    "broken-links": "Shoppers following the link reach a dead end and may leave; search engines lower the site's ranking for broken links.",
    "accessibility": "Shoppers using screen readers, keyboards or magnification cannot use the element, which also breaks WCAG 2.2 AA and creates legal risk (European Accessibility Act, ADA).",
    "ledger": "Money is lost, created or paid twice, and the records cannot prove what happened. The bank must put it right, and may have to report it to the regulator.",
    "bank-math": "Customers see wrong balances, or money moves the wrong way, which loses money and trust and may have to be reported to the regulator.",
    "cart-math": "Customers are charged the wrong amount (or shown a total that cannot be paid), which loses money or trust and can breach consumer-protection rules on price display.",
    "ai-judge": "Depends on the behaviour: the AI judged it would mislead a customer or break the flow. Confirm the impact when reviewing it.",
}
POSSIBLE_CAUSE = {
    "page-errors": "Often a script reading data that is missing on this page. The stack in the details shows where to look.",
    "console-errors": "Often a failing request or script. The message names the call that failed.",
    "http-5xx-page": "Not known. The error came from opening the page, with no input entered, so it may be a brief outage, a limit on automated traffic or a server fault. Check whether it happens again.",
    "http-5xx": "Often input the server does not validate. The steps show the values that were entered before the error.",
    "broken-links": "Often a page that was removed, renamed or never created, without a redirect.",
    "accessibility": "Often an element built without the name, role or contrast the rule requires. The details name the rule and element.",
    "ledger": "Often the two sides of a movement saved separately, a balance changed before the checks finish, or a submission with nothing to mark it as already done.",
    "bank-math": "Often an amount the server does not check, or a total worked out separately from the balances it adds up.",
    "cart-math": "Often a total or discount that is not recalculated when the cart's lines change.",
}
NOT_INVESTIGATED = "This is a typical cause for this kind of problem, not the result of an investigation."
ACCEPTANCE = {
    "page-errors": ["The steps to reproduce run with no uncaught script error.", "The regression test and every test around the bug pass."],
    "console-errors": ["The steps to reproduce log no console error.", "The regression test and every test around the bug pass."],
    "http-5xx-page": ["The page opens without a 5xx error, on repeated tries.", "The regression test and every test around the bug pass."],
    "http-5xx": [
        "The input is rejected with a 4xx response and a clear message, or accepted correctly; never a 5xx.",
        "Neighbouring values (either side, zero, negative) behave the same way.",
        "The regression test and every test around the bug pass.",
    ],
    "broken-links": ["The link opens a page that exists (200), or redirects to one.", "The regression test passes."],
    "accessibility": [
        "axe reports no serious or critical violation on the page.",
        "The element can be used with a keyboard and a screen reader.",
        "The regression test passes.",
    ],
    "ledger": [
        "The rule holds after the same steps: the balances and both histories agree to the cent.",
        "The same is true after a double click, a refresh, and a refused transaction.",
        "The regression test and every test around the bug pass.",
    ],
    "bank-math": [
        "A transfer or payment of zero or less is refused with a clear message, and no balance changes.",
        "The total on the accounts page equals the sum of the accounts.",
        "The regression test and every test around the bug pass.",
    ],
    "cart-math": [
        "Subtotal equals the sum of the lines, total equals subtotal minus discounts, a total is never negative and an empty cart totals 0, after any sequence of changes.",
        "The same holds after a refresh, going back, and repeating the steps.",
        "The regression test and every test around the bug pass.",
    ],
    "ai-judge": [
        "A tester confirms the behaviour is a defect and agrees the expected behaviour.",
        "A deterministic check is added for it.",
    ],
}
SEVERITY_MEANING = {
    "sev-critical": "Blocks a core journey, loses data or money, or is a security risk. Fix now.",
    "sev-high": "A core journey fails or gives a wrong result for some shoppers. Fix before release.",
    "sev-medium": "A feature misbehaves but there is a way round it, or the page breaks a standard. Fix soon.",
    "sev-low": "Cosmetic or minor, with little effect on shoppers. Fix when convenient.",
}
OUT_OF_SCOPE = [
    "Load and performance testing, and active security scanning (never run against a hosted store).",
    "Shopify's hosted checkout and real payments: payments are test mode only.",
    "Bypassing CAPTCHA or bot protection: a session stops when one appears.",
    "Customer accounts and cross-browser runs: sessions run in Chromium (see the README's coverage notes).",
]


def session_outcome(run: Mapping[str, Any], session: Mapping[str, Any]) -> str:
    """failed: found a bug; passed: finished and found none; incomplete or error: could not finish, so no result."""
    if session["status"] == "error":
        return "error"
    if any(f["charterId"] == session["charterId"] for f in run["findings"]):
        return "failed"
    return "incomplete" if session["status"] in UNFINISHED else "passed"


def finished(session: Mapping[str, Any]) -> bool:
    return session["status"] not in UNFINISHED


def is_around(test: Mapping[str, Any]) -> bool:
    """A test around a bug, rather than the bug's own test."""
    return bool(test.get("aroundOf")) or "_around_" in str(test.get("id", ""))


def around_of(test: Mapping[str, Any]) -> str | None:
    """The bug a test around a bug is about (older results name it only in the title)."""
    if not is_around(test):
        return None
    m = re.match(r"^\[(fp-[0-9a-f]{8})\]", str(test.get("title", "")))
    return test.get("aroundOf") or (m.group(1) if m else None)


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
        return f"{'Double-click' if a.get('double') else 'Click'} {named}"
    if kind == "fill":
        if not roles:
            field = re.search(r'\[name=\\?"([^"\\]+)', step.get("code", ""))
            named = f'the "{field.group(1)}" field' if field else "the field"
        if ".select_option(" in step.get("code", ""):
            return f'Choose "{a.get("value", "")}" in {named}'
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


def _advice_key(d: Mapping[str, Any]) -> str:
    """Which advice fits a defect: a server error with nothing entered is not about input."""
    entered = any(st["description"].startswith("Enter ") for st in d["steps"])
    return "http-5xx-page" if d["oracle"] == "http-5xx" and not entered else d["oracle"]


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


def _hypotheses(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Each hypothesis the session stated, once, with its clearest result: later steps can settle what earlier ones could not."""

    def rank(result: str | None) -> int:
        return {"confirmed": 2, "not-met": 2, "ruled-out": 1, "met": 1}.get(result or "", 0)

    out: dict[str, dict[str, Any]] = {}
    for st in steps:
        idea, ev = st.get("hypothesis"), st.get("evaluation") or {}
        if not idea:
            continue
        h = out.setdefault(
            idea["statement"],
            {
                "statement": idea["statement"],
                "testId": None,
                "test": None,
                "expected": None,
                "actual": "",
                "result": "unclear",
                "packTest": None,
            },
        )
        if idea.get("testId"):
            h |= {"testId": idea["testId"], "test": idea.get("test"), "expected": idea.get("expectedResult")}
        if rank(ev.get("hypothesis")) >= rank(h["result"]):
            h |= {"result": ev.get("hypothesis") or "unclear", "actual": ev.get("actual") or ""}
        if rank(ev.get("packTest")) > rank(h["packTest"]):
            h["packTest"] = ev["packTest"]
    return list(out.values())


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
                **({"hypotheses": found} if (found := _hypotheses(steps)) else {}),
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
        **({"aiSteps": ai_steps(run.get("sessions", []))} if run.get("decider") in AI_NAMES else {}),
        "seed": run.get("seed"),
        "startedAt": run.get("startedAt"),
        "finishedAt": run.get("finishedAt"),
        "sessions": sessions,
        "plan": run.get("plan", []),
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
        "packVersions": result.get("packVersions"),
        "tests": [
            {k: t.get(k) for k in ("id", "title", "file", "fingerprint", "aroundOf", "outcome", "durationMs", "error")}
            for t in result.get("tests", [])
        ],
    }


def load_history(paths: list[Path], previous: dict[str, Any] | None = None) -> dict[str, Any]:
    """Every run found in the folders, merged with an earlier history by run id; the newest HISTORY_LIMIT of each kind for each target."""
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
        """A target that runs often must not push out the runs of the others."""
        kept, count = [], Counter[str]()
        for r in sorted((r for r in runs.values() if r["kind"] == kind), key=lambda r: _ts(r.get("startedAt")), reverse=True):
            targets = _run_target_list(r)
            if any(count[t] < HISTORY_LIMIT for t in targets):
                kept.append(r)
            count.update(targets)
        return kept[::-1]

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


AI_NAMES = {"claude": "Claude", "llm": "OpenAI"}


def ai_steps(sessions: Iterable[Mapping[str, Any]]) -> int:
    """How many steps an AI really chose or judged: when it cannot be reached, the offline rules do them instead."""
    return sum(1 for s in sessions for x in s.get("steps", []) if x.get("hypothesis") or (x.get("evaluation") or {}).get("by") == "ai")


def explored_by(run: Mapping[str, Any]) -> str:
    """Who really chose the steps of a run in the history, whatever decision maker it was started with."""
    ai = AI_NAMES.get(run.get("decider") or "")
    if ai is None:
        return "Offline rules"
    by_ai, steps = run.get("aiSteps"), sum(s["steps"] for s in run["sessions"])
    if by_ai is None or (steps and by_ai == steps):  # None: recorded before this was counted
        return ai
    if not steps:
        return "Nobody: no session could start"
    return f"{ai} ({by_ai} of {steps} steps) and offline rules" if by_ai else f"Offline rules ({ai} was not available)"


def _explorers(runs: list[dict[str, Any]]) -> str:
    """Who chose the steps of these runs: only an AI that was really used is named."""
    by = [explored_by(r) for r in runs]
    used = {k for k, name in AI_NAMES.items() if any(b.startswith(name) for b in by)}
    used |= {"heuristic"} if any("ffline rules" in b for b in by) else set()
    names = [name for key, name in (("claude", "Claude API"), ("llm", "OpenAI API"), ("heuristic", "offline rules (no AI)")) if key in used]
    return " and ".join(names) or "no explorations yet"


def _table(caption: str, columns: list[str], rows: list[list[Any]], collapsed: bool = False) -> dict[str, Any]:
    """A table; collapsed tables are shown folded (a <details>) in the HTML reports."""
    return {"type": "table", "caption": caption, "columns": columns, "rows": rows, "collapsed": collapsed}


def _note(text: str, tone: str = "") -> dict[str, Any]:
    """A highlighted note; tone is a status (failed, blocked, passed) for its colour."""
    return {"type": "note", "text": text, "tone": tone}


def _pct(n: float, d: float) -> str:
    return f"{100 * n / d:.1f}%" if d else "—"


def _secs(ms: float) -> str:
    s = round(ms / 1000)
    return f"{s // 60}m {s % 60:02d}s" if s >= 60 else f"{ms / 1000:.1f}s"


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
                    "runsOfTarget": sum(1 for r in history["explorations"] if r["target"] == run["target"]),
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
        found_again = latest is not None and _ts(d["lastSeenAt"]) > _ts(d["regressionResults"][-1][0])
        ever_failed = any(outcome == "failed" for _, outcome, _ in d["regressionResults"])
        test = pack.get(fp)
        d["regressionTest"] = (
            test["file"]
            if test
            else next((t["file"] for r in history["explorations"] for t in r["regressionTests"] if t["fingerprint"] == fp), None)
        )
        if not d["deterministic"]:
            d["status"] = "Needs review"
        elif latest == "passed" and d["target"] == PRACTICE_TARGET:
            d["status"] = "Fixed (passes on the fixed version)"
        elif latest == "passed" and found_again:
            d["status"] = "Open (found again after its test passed)"
        elif latest == "passed" and not ever_failed:
            d["status"] = "Open (its test has never reproduced it)"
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


def _reproducibility(d: Mapping[str, Any]) -> str:
    """What the runs show about how often the defect appears; nothing is claimed that has not been run."""
    results = [outcome for _, outcome, _ in d["regressionResults"] if outcome in ("passed", "failed")]
    found = f"Found in {d['timesSeen']} of {d['runsOfTarget']} exploration run(s)."
    if not results:
        return f"{found} Not confirmed yet: its regression test has not run."
    failed = results.count("failed")
    version = " of the fixed version" if d["target"] == PRACTICE_TARGET else ""
    return f"{found} Its regression test reproduced it in {failed} of {len(results)} run(s){version}."


def build_reports(
    history: dict[str, Any],
    catalog: list[dict[str, Any]],
    pack_tests: list[dict[str, Any]],
    target_areas: Mapping[str, list[str]] | None = None,
    target_names: Mapping[str, str] | None = None,
    manifests: Mapping[str, PackManifest] | None = None,
) -> dict[str, Any]:
    """
    The four reports, as titled lists of blocks. catalog: charters (id, title, area); pack_tests: the regression pack now;
    target_names: each target's display name (config.target_names), so every run and defect names its target;
    manifests: each target's regression pack versions.
    """
    _TARGET_NAMES.clear()
    _TARGET_NAMES.update(target_names or {})
    charters = {c["id"]: c for c in catalog}
    pack = {t["fingerprint"]: t for t in pack_tests if t.get("fingerprint")}
    # console errors from the hosting platform's own scripts are observations, not defects of the target
    platform: dict[str, dict[str, Any]] = {}
    explorations, regressions = [], history["regressions"]
    for run in history["explorations"]:
        noise = [f for f in run["findings"] if is_platform_noise(f["oracle"], f["detail"] or "")]
        platform.update({f["fingerprint"]: f for f in noise})
        explorations.append({**run, "findings": [f for f in run["findings"] if f not in noise]})
    history = {**history, "explorations": explorations}
    # only the approaches that can run on these targets count towards coverage
    ran = {s["charterId"] for r in explorations for s in r["sessions"]}
    areas = {a for t in {r["target"] for r in explorations} for a in (target_areas or {}).get(t, [])}
    applicable = {cid: c for cid, c in charters.items() if not areas or c["area"] in areas or cid in ran}
    defects = _defects(history, charters, pack)
    retired = retired_in((manifests or {}).values())
    for d in defects:
        d["retired"] = retired.get(d["fingerprint"])
    generated = datetime.now(UTC).isoformat(timespec="seconds")
    return {
        "generatedAt": generated,
        "sources": {"explorations": len(explorations), "regressions": len(regressions)},
        "targets": all_targets(explorations + regressions),
        "reports": {
            "exploratory": _exploratory(explorations, applicable, target_areas or {}),
            "regression": _regression(regressions, defects, pack_tests, manifests or {}),
            "scenarios": _scenarios(explorations, regressions, defects, charters),
            "defects": _defect_summary(defects, explorations, regressions, applicable, list(platform.values())),
        },
    }


def history_for(history: dict[str, Any], target: str) -> dict[str, Any]:
    """One target's part of the history: its explorations, and its tests of each regression run (a run can cover several packs)."""
    regressions = []
    for r in history["regressions"]:
        tests = [t for t in r["tests"] if target_of_test(t["id"]) == target]
        if not tests:
            continue
        counts = Counter(t["outcome"] for t in tests)
        summary = {"total": len(tests), **{k: counts[k] for k in ("passed", "failed", "flaky", "skipped")}}
        versions = {t: v for t, v in (r.get("packVersions") or {}).items() if t == target}
        regressions.append({**r, "tests": tests, "summary": summary, "packVersions": versions})
    return {**history, "explorations": [r for r in history["explorations"] if r["target"] == target], "regressions": regressions}


def build_target_reports(
    history: dict[str, Any],
    catalog: list[dict[str, Any]],
    pack_tests: list[dict[str, Any]],
    target_areas: Mapping[str, list[str]],
    target_names: Mapping[str, str],
    manifests: Mapping[str, PackManifest],
) -> dict[str, dict[str, Any]]:
    """A full set of the four reports for each target that has runs, from that target's runs, tests and pack only."""
    seen = {r["target"] for r in history["explorations"]} | {target_of_test(t["id"]) for r in history["regressions"] for t in r["tests"]}
    out = {}
    for target in [*(t for t in target_names if t in seen), *sorted(t for t in seen if t and t not in target_names)]:
        out[target] = build_reports(
            history_for(history, target),
            catalog,
            [t for t in pack_tests if target_of_test(t["id"]) == target],
            {t: a for t, a in target_areas.items() if t == target},
            target_names,
            {t: m for t, m in manifests.items() if t == target},
        )
    return out


def _exploratory(
    runs: list[dict[str, Any]], charters: Mapping[str, dict[str, Any]], target_areas: Mapping[str, list[str]]
) -> list[dict[str, Any]]:
    sessions = [(r, s) for r in runs for s in r["sessions"]]

    per_run = [Counter(session_outcome(r, s) for s in r["sessions"]) for r in runs]
    passed, failed, incomplete, errors = (sum(c[k] for c in per_run) for k in ("passed", "failed", "incomplete", "error"))
    ended = sum(1 for _, s in sessions if finished(s))
    steps = sum(s["steps"] for _, s in sessions)
    bugs = {f["fingerprint"]: f for r in runs for f in r["findings"]}
    added = [(r, t) for r in runs for t in r["regressionTests"] if t.get("status") == "created"]
    around_added = sum(t.get("around", 0) for r in runs for t in r["regressionTests"])
    ran = Counter(s["charterId"] for _, s in sessions)
    covered = {s["charterId"] for _, s in sessions if finished(s)}
    targets = sorted({r["target"] for r in runs})
    areas_all = sorted({a for t in targets for a in target_areas.get(t, [])})
    areas_run = sorted({charters[c]["area"] for c in ran if c in charters})
    pages = sorted({p for _, s in sessions for p in s["pages"]})
    verdicts: Counter[str] = Counter()
    for _, s in sessions:
        verdicts.update(s["verdicts"])
    labels = _labels(runs)
    total_ms = sum(s["durationMs"] for _, s in sessions)
    title = {cid: f"{c.get('number', '')}. {c['title']}".lstrip(". ") for cid, c in charters.items()}

    # results by approach category
    cats: dict[str, Counter[str]] = {}
    cat_ms: Counter[str] = Counter()
    cat_steps: Counter[str] = Counter()
    for r, s in sessions:
        cat = charters.get(s["charterId"], {}).get("category", "Other")
        cats.setdefault(cat, Counter())[session_outcome(r, s)] += 1
        cat_ms[cat] += s["durationMs"]
        cat_steps[cat] += s["steps"]
    order = list(dict.fromkeys([c.get("category", "Other") for c in charters.values()] + list(cats)))
    order = [c for c in order if c in cats]
    approaches_in = Counter(c.get("category", "Other") for c in charters.values())

    blocks: list[dict[str, Any]] = [
        _kpis(
            ("Approaches", len(charters), "that apply to the target"),
            ("Sessions executed", len(sessions), f"{len(runs)} run(s)"),
            ("Sessions finished", f"{ended}/{len(sessions)}", "not stuck, blocked or in error"),
            ("Passed", passed, "finished, no bug found"),
            ("Failed", failed, "bugs found"),
            ("Incomplete", incomplete, "stuck or blocked: no result"),
            ("Errors", errors, "stopped with an error"),
            ("Pass rate", _pct(passed, passed + failed), "sessions with a result"),
            ("Test steps", steps, f"{verdicts['unexpected']} unexpected"),
            ("Wall-clock time", _secs(total_ms), "all sessions"),
            ("Approaches covered", f"{len(covered)}/{len(charters)}", "finished at least once"),
            ("Bugs found", len(bugs), "unique"),
            ("Regression tests added", len(added), f"{around_added} more around the bugs"),
        ),
        _chart(
            "exploratory-results",
            "donut",
            "Session results",
            "Every exploratory session: passed (finished, no bug found), failed (bugs found), incomplete (stuck or blocked) or stopped with an error.",
            ["Result", "Sessions"],
            [["Passed", passed], ["Failed (bugs found)", failed], ["Incomplete", incomplete], ["Error", errors]],
            parts=[
                Series("Passed", [passed], "good"),
                Series("Failed", [failed], "critical"),
                Series("Incomplete", [incomplete], "warning"),
                Series("Error", [errors], "neutral"),
            ],
            centre=_pct(passed, passed + failed),
            centre_label="pass rate",
        ),
        _p(
            "One session per charter (exploratory testing approach) in each run. A session passes when it finishes without finding a bug and "
            "fails when it finds one or more; every step is judged by comparing the actual behaviour with the expected behaviour. Pass rate is "
            "over sessions with a result. A session that got stuck or was blocked before finding anything is incomplete: it shows nothing about "
            "whether the approach would find a bug. Sessions run in Chromium through Playwright."
        ),
    ]
    if len(sessions) > ended:
        blocks.append(
            _note(
                f"{len(sessions) - ended} of {len(sessions)} session(s) did not finish. What they would have found is not known, "
                "so a low number of bugs here is not evidence of quality.",
                "blocked",
            )
        )
    if errors:
        blocks.append(
            _note(f"{errors} session(s) stopped with an error, not failed: the error is recorded and the run went on.", "blocked")
        )
    blocks += [
        _h("Results by approach category"),
        _chart(
            "exploratory-categories",
            "columns",
            "Results by approach category",
            "Stacked columns per category of approaches: sessions passed, failed (bugs found), incomplete and stopped with an error.",
            ["Category", "Passed", "Failed", "Incomplete", "Error"],
            [[c, cats[c]["passed"], cats[c]["failed"], cats[c]["incomplete"], cats[c]["error"]] for c in order],
            categories=[c.split(" ")[0] for c in order],
            series=[
                Series("Passed", [cats[c]["passed"] for c in order], "good"),
                Series("Failed", [cats[c]["failed"] for c in order], "critical"),
                Series("Incomplete", [cats[c]["incomplete"] for c in order], "warning"),
                Series("Error", [cats[c]["error"] for c in order], "neutral"),
            ],
            stacked=True,
        ),
        _table(
            "Results by approach category",
            ["Category", "Approaches", "Sessions", "Passed", "Failed", "Incomplete", "Error", "Pass rate", "Steps", "Time"],
            [
                [
                    c,
                    approaches_in[c],
                    sum(cats[c].values()),
                    cats[c]["passed"],
                    cats[c]["failed"],
                    cats[c]["incomplete"],
                    cats[c]["error"],
                    _pct(cats[c]["passed"], cats[c]["passed"] + cats[c]["failed"]),
                    cat_steps[c],
                    _secs(cat_ms[c]),
                ]
                for c in order
            ]
            + (
                [
                    [
                        "Total",
                        len(charters),
                        len(sessions),
                        passed,
                        failed,
                        incomplete,
                        errors,
                        _pct(passed, passed + failed),
                        steps,
                        _secs(total_ms),
                    ]
                ]
                if order
                else []
            ),
        ),
        _chart(
            "exploratory-category-time",
            "hbars",
            "Execution time by category (seconds)",
            "Total time the sessions of each category took.",
            ["Category", "Seconds"],
            [[c, round(cat_ms[c] / 1000)] for c in order],
            rows=[(c, round(cat_ms[c] / 1000)) for c in order],
        ),
        _h("Results per run"),
        _chart(
            "exploratory-sessions",
            "columns",
            "Sessions passed and failed per run",
            "Stacked columns per exploration run: sessions that finished and found no bug (passed), found bugs (failed), did not finish (incomplete) or stopped with an error.",
            ["Run", "Run id", "Passed", "Failed", "Incomplete", "Error"],
            [
                [labels[i], _run_link(r["id"]), c["passed"], c["failed"], c["incomplete"], c["error"]]
                for i, (r, c) in enumerate(zip(runs, per_run, strict=True))
            ],
            categories=labels,
            series=[
                Series("Passed", [c["passed"] for c in per_run], "good"),
                Series("Failed (bugs found)", [c["failed"] for c in per_run], "critical"),
                Series("Incomplete", [c["incomplete"] for c in per_run], "warning"),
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
            "Grouped columns per run: bugs found, new regression tests for them, and new tests around them.",
            ["Run", "Run id", "Bugs found", "Regression tests added", "Tests around the bugs"],
            [
                [
                    labels[i],
                    _run_link(r["id"]),
                    len(r["findings"]),
                    sum(1 for t in r["regressionTests"] if t.get("status") == "created"),
                    sum(t.get("around", 0) for t in r["regressionTests"]),
                ]
                for i, r in enumerate(runs)
            ],
            categories=labels,
            series=[
                Series("Bugs found", [len(r["findings"]) for r in runs]),
                Series("Regression tests added", [sum(1 for t in r["regressionTests"] if t.get("status") == "created") for r in runs]),
                Series("Tests around the bugs", [sum(t.get("around", 0) for t in r["regressionTests"]) for r in runs]),
            ],
        ),
        _table(
            "Every exploration run",
            [
                "Run",
                "Started",
                "Target",
                "Depth",
                "Explored by",
                "Sessions (passed / failed / incomplete)",
                "Steps",
                "Bugs found",
                "Tests added",
            ],
            [
                [
                    _run_link(r["id"]),
                    _date(r["startedAt"]),
                    _target(r["target"]),
                    r["mode"],
                    explored_by(r),
                    f"{c['passed']} / {c['failed']} / {c['incomplete']}" + (f" ({c['error']} errors)" if c["error"] else ""),
                    sum(s["steps"] for s in r["sessions"]),
                    len(r["findings"]),
                    sum(1 for t in r["regressionTests"] if t.get("status") == "created"),
                ]
                for r, c in zip(runs, per_run, strict=True)
            ],
        ),
        _h("Bugs found by severity"),
        _chart(
            "exploratory-severity",
            "hbars",
            "Bugs found by severity",
            "Unique bugs the sessions found, by severity.",
            ["Severity", "Bugs"],
            [[SEVERITY_NAME[k], sum(1 for f in bugs.values() if f["severity"] == k)] for k in SEVERITIES],
            rows=[(SEVERITY_NAME[k], sum(1 for f in bugs.values() if f["severity"] == k)) for k in SEVERITIES],
        ),
        _h("Test coverage"),
        _p(
            f"Approaches: {len(covered)} of the {len(charters)} that apply to the target have finished a session. Areas: {len(areas_run)} of {len(areas_all) or len(areas_run)} "
            f"areas of the targets were explored. Pages: {len(pages)} distinct pages were visited."
        ),
        _chart(
            "exploratory-coverage",
            "meters",
            "Exploratory test coverage",
            "Share of the approaches that apply to the target (finished at least once) and the targets' areas that the runs covered.",
            ["Measure", "Covered", "Total"],
            [
                ["Approaches (charters) finished", len(covered), len(charters)],
                ["Target areas explored", len(areas_run), len(areas_all) or len(areas_run)],
            ],
            rows=[
                ("Approaches (charters) finished", len(covered), len(charters)),
                ("Target areas explored", len(areas_run), len(areas_all) or len(areas_run)),
            ],
        ),
        _chart(
            "exploratory-approaches",
            "hbars",
            "Sessions run per exploratory approach",
            "How many sessions each approach in the catalogue has run; an approach with 0 has not been covered yet.",
            ["Approach", "Area", "Sessions"],
            [[title[cid], c["area"], ran.get(cid, 0)] for cid, c in charters.items()],
            rows=[(title[cid], ran.get(cid, 0)) for cid, c in charters.items()],
        ),
        _table(
            "Approach traceability table",
            ["#", "Approach", "Category", "Area", "Sessions", "Passed", "Failed", "Incomplete", "Error", "Status"],
            [
                [
                    c.get("number", ""),
                    c["title"],
                    c.get("category", "—"),
                    c["area"],
                    ran.get(cid, 0),
                    sum(1 for r, s in sessions if s["charterId"] == cid and session_outcome(r, s) == "passed"),
                    sum(1 for r, s in sessions if s["charterId"] == cid and session_outcome(r, s) == "failed"),
                    sum(1 for r, s in sessions if s["charterId"] == cid and session_outcome(r, s) == "incomplete"),
                    sum(1 for r, s in sessions if s["charterId"] == cid and session_outcome(r, s) == "error"),
                    "Covered" if cid in covered else "Never finished" if ran.get(cid) else "Not run",
                ]
                for cid, c in charters.items()
            ],
            collapsed=True,
        ),
        _h("Slowest sessions"),
        _chart(
            "exploratory-slowest",
            "hbars",
            "Slowest 10 sessions (seconds)",
            "The ten longest sessions, across all runs.",
            ["Session", "Seconds"],
            [[f"{title.get(s['charterId'], s['charterId'])} ({r['id']})", round(s["durationMs"] / 1000, 1)] for r, s in _slowest(sessions)],
            rows=[(title.get(s["charterId"], s["charterId"]), round(s["durationMs"] / 1000, 1)) for _, s in _slowest(sessions)],
        ),
        _h("Failed sessions"),
        _p("Sessions in the latest run that found bugs. Each bug is a defect in the defect and QA summary, with its regression test."),
        _table(
            "Failed sessions in the latest run",
            ["Approach", "Run", "Bugs found"],
            [
                [
                    title.get(s["charterId"], s["charterId"]),
                    _run_link(runs[-1]["id"]),
                    "; ".join(
                        f"{f['title']} ({SEVERITY_NAME.get(f['severity'], f['severity'])})"
                        for f in runs[-1]["findings"]
                        if f["charterId"] == s["charterId"]
                    ),
                ]
                for s in (runs[-1]["sessions"] if runs else [])
                if session_outcome(runs[-1], s) == "failed"
            ],
        ),
        _h("Sessions stopped early"),
        _p("Sessions that ended before their step budget: out of time, stuck, stopped by the agent, blocked by a CAPTCHA, or an error."),
        _table(
            "Sessions stopped early in the latest run",
            ["Approach", "Status", "Reason", "Steps"],
            [
                [title.get(s["charterId"], s["charterId"]), s["status"], s["stopReason"], s["steps"]]
                for s in (runs[-1]["sessions"] if runs else [])
                if s["status"] != "completed"
            ],
        ),
        *_plan_blocks(runs),
        *_hypothesis_blocks(sessions, charters),
        _h("Tests added to the regression pack, by run"),
        _p(
            "Every deterministic bug a run finds becomes a pytest regression test, plus tests around it for what the bug or its fix "
            "may affect: neighbouring values, the steps repeated, refresh and back, and every check watching. "
            "A bug found again by a later run keeps its existing tests."
        ),
    ]
    for r in runs:
        tests = r["regressionTests"]
        if not tests:
            continue
        blocks.append(
            _table(
                f"Run {r['id']} ({_date(r['startedAt'])})",
                ["Regression test", "Bug", "Added by this run?", "Tests around the bug"],
                [
                    [
                        {"text": t["file"], "file": t["file"]},
                        t["title"],
                        "Yes, new" if t.get("status") == "created" else "No, already in the pack",
                        (f"{t['around']} new" if t.get("around") else "Already in the pack") if t.get("aroundFile") else "None",
                    ]
                    for t in tests
                ],
            )
        )
    if not any(r["regressionTests"] for r in runs):
        blocks.append(_p("No regression tests have been added yet."))
    blocks += [
        _h("Environment"),
        _table(
            "Environment",
            ["Targets", "Runs", "Tooling", "Browser"],
            [
                [
                    ", ".join(map(_target, targets)) or "—",
                    f"{len(runs)} run(s): depth {', '.join(sorted({r['mode'] for r in runs if r.get('mode')})) or '—'}; "
                    f"explored by {_explorers(runs)}",
                    f"Python, Playwright, LangGraph, {_explorers(runs)}, pytest, SQLite, Allure",
                    "Chromium (Playwright), desktop viewport",
                ]
            ],
        ),
    ]
    return blocks


def _plan_blocks(runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The plans the AI made; nothing when every approach was ticked by a person or went by priority."""
    planned = [r for r in runs if any(p["by"] == "ai" for p in r.get("plan") or [])]
    if not planned:
        return []
    who = {"ai": "AI", "priority": "Priority", "person": "Tester"}
    return [
        _h("Runs planned by the AI"),
        _p(
            "Before each session the AI chose the approach to run next, from what earlier runs learnt and what the run had found so far. "
            "*Priority* means that its reply could not be used, or that one approach was left."
        ),
        _table(
            "Approaches in the order they ran",
            ["Run", "Order", "Approach", "Chosen by", "Why"],
            [[_run_link(r["id"]), n, p["title"], who[p["by"]], p["reason"]] for r in planned for n, p in enumerate(r["plan"], 1)],
        ),
    ]


def _hypothesis_blocks(
    sessions: list[tuple[dict[str, Any], dict[str, Any]]], charters: Mapping[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    """The AI's hypotheses and how they compare with the test pack; nothing for targets whose runs state none."""
    rows = [(r, s, h) for r, s in sessions for h in s.get("hypotheses", [])]
    if not rows:
        return []
    result = {"confirmed": "Problem seen", "ruled-out": "Ruled out", "unclear": "Unclear"}
    pack = {"met": "Met", "not-met": "Not met"}
    count = Counter(h["result"] for _, _, h in rows)
    tested = {h["testId"] for _, _, h in rows if h["packTest"] in pack}
    return [
        _h("Hypotheses tested by the AI"),
        _p(
            f"Before each action the AI states a problem that may exist, then judges whether it was seen. {len(rows)} hypotheses: "
            f"{count['confirmed']} seen, {count['ruled-out']} ruled out, {count['unclear']} unclear. {len(tested)} test(s) of the exploratory "
            "test pack were compared with their expected result. These are AI judgements: confirm them before relying on them."
        ),
        _table(
            "Hypotheses, compared with the test pack",
            ["Run", "Approach", "Hypothesis", "Result", "Test pack test", "Expected result", "Actual result", "Expected result met?"],
            [
                [
                    _run_link(r["id"]),
                    charters.get(s["charterId"], {}).get("title") or s["charterId"],
                    h["statement"],
                    result.get(h["result"], h["result"]),
                    f"{h['testId']} {h['test']}" if h["testId"] else "—",
                    h["expected"] or "—",
                    h["actual"] or "—",
                    pack.get(h["packTest"], "Not tested") if h["testId"] else "—",
                ]
                for r, s, h in rows
            ],
        ),
    ]


def _slowest(sessions: list[tuple[dict[str, Any], dict[str, Any]]], n: int = 10) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    return sorted(sessions, key=lambda rs: -rs[1]["durationMs"])[:n]


def _regression(
    runs: list[dict[str, Any]], defects: list[dict[str, Any]], pack_tests: list[dict[str, Any]], manifests: Mapping[str, PackManifest]
) -> list[dict[str, Any]]:
    labels = _labels(runs)
    s = [r["summary"] for r in runs]
    executed = sum(x.get("total", 0) for x in s)
    rate = [100 * x.get("passed", 0) / x["total"] if x.get("total") else 0 for x in s]
    deterministic = [d for d in defects if d["deterministic"]]
    covered = [d for d in deterministic if d["regressionTest"]]
    severity_of = {t["fingerprint"]: t["severity"] for t in pack_tests if t.get("fingerprint") and t.get("severity")}
    severity_of |= {d["fingerprint"]: d["severity"] for d in defects}
    latest = runs[-1] if runs else None
    tests = latest["tests"] if latest else []

    def kind(t: Mapping[str, Any]) -> str:
        return "Tests around bugs" if is_around(t) else "Bug tests"

    def bug_of(t: Mapping[str, Any]) -> str:
        if t.get("fingerprint") or t.get("aroundOf"):
            return t.get("fingerprint") or t.get("aroundOf") or ""
        m = re.match(r"^\[(fp-[0-9a-f]{8})\]", t.get("title", ""))
        return m.group(1) if m else ""

    def name(t: Mapping[str, Any]) -> str:
        return re.sub(r"^\[fp-[0-9a-f]{8}\]\s*", "", t["title"])

    o = Counter(t["outcome"] for t in tests)
    flaky = latest["summary"].get("flaky", 0) if latest else 0
    latest_ms = sum(t.get("durationMs") or 0 for t in tests)
    by_kind: dict[str, Counter[str]] = {}
    kind_ms: Counter[str] = Counter()
    by_sev: dict[str, Counter[str]] = {}
    for t in tests:
        by_kind.setdefault(kind(t), Counter())[t["outcome"]] += 1
        kind_ms[kind(t)] += t.get("durationMs") or 0
        by_sev.setdefault(severity_of.get(bug_of(t), "unknown"), Counter())[t["outcome"]] += 1
    kinds = [k for k in ("Bug tests", "Tests around bugs") if k in by_kind]
    sevs = [k for k in [*SEVERITIES, "unknown"] if k in by_sev]
    bug_pack = [t for t in pack_tests if not is_around(t)]
    around_pack = [t for t in pack_tests if is_around(t)]
    by_check: dict[str, list[int]] = {}
    for d in defects:
        row = by_check.setdefault(CHECK_NAME.get(d["oracle"], d["oracle"]), [0, 0])
        row[1] += 1
        row[0] += 1 if d["regressionTest"] else 0
    history: dict[str, list[str]] = {}
    last: dict[str, dict[str, Any]] = {}
    for r in runs:
        for t in r["tests"]:
            history.setdefault(t["id"], []).append(t["outcome"])
            last[t["id"]] = {**t, "run": r["id"], "at": r["startedAt"]}
    icon = {"passed": "✓", "failed": "✗", "skipped": "–"}

    def trace(d: dict[str, Any]) -> list[Any]:
        own = [t for t in tests if not is_around(t) and bug_of(t) == d["fingerprint"]]
        near = Counter(t["outcome"] for t in tests if is_around(t) and bug_of(t) == d["fingerprint"])
        result = own[-1]["outcome"] if own else "not run"
        if d["retired"]:
            status = f"Retired in v{d['retired']}"
        elif not own:
            status = "Not run"
        elif result == "failed" or near["failed"]:
            status = "Not guarded: failing"
        else:
            status = "Guarded"
        return [
            d["id"],
            _target(d["target"]),
            d["title"],
            SEVERITY_NAME.get(d["severity"], d["severity"]),
            {"text": d["regressionTest"], "file": d["regressionTest"]} if d["regressionTest"] else "None",
            result.capitalize(),
            f"{near['passed']} passed · {near['failed']} failed · {near['skipped']} skipped" if sum(near.values()) else "None run",
            status,
        ]

    blocks: list[dict[str, Any]] = [
        _kpis(
            ("Tests in the pack", len(pack_tests), f"{len(bug_pack)} bug tests · {len(around_pack)} around them"),
            ("Pack version", next(iter(manifests.values())).version, f"{len(next(iter(manifests.values())).versions)} version(s)")
            if len(manifests) == 1
            else ("Regression packs", len(manifests), " · ".join(f"{t} {m.version}" for t, m in manifests.items()) or "no versions yet"),
            ("Test executions", executed, f"{len(runs)} run(s)"),
            ("Passed", o["passed"], "latest run"),
            ("Failed", o["failed"], "latest run"),
            ("Skipped", o["skipped"], "variant not applicable"),
            ("Flaky", flaky, "latest run"),
            ("Pass rate (verified)", _pct(o["passed"], o["passed"] + o["failed"]), "latest run"),
            ("Wall-clock time", _secs(latest_ms), "latest run"),
            ("Bug coverage", f"{len(covered)}/{len(deterministic)}", "bugs with a regression test"),
            ("Bugs fully guarded", sum(1 for d in deterministic if trace(d)[-1] == "Guarded"), "bug test and tests around it pass"),
        ),
        _chart(
            "regression-results",
            "donut",
            "Test results (latest run)",
            "Every test of the latest regression run: passed, failed, flaky or skipped.",
            ["Result", "Tests"],
            [["Passed", o["passed"]], ["Failed", o["failed"]], ["Flaky", flaky], ["Skipped", o["skipped"]]],
            parts=[
                Series("Passed", [o["passed"]], "good"),
                Series("Failed", [o["failed"]], "critical"),
                Series("Flaky", [flaky], "warning"),
                Series("Skipped", [o["skipped"]], "neutral"),
            ],
            centre=_pct(o["passed"], o["passed"] + o["failed"]),
            centre_label="pass rate",
        ),
        _p(
            "The regression pack holds one pytest + Playwright test for every deterministic bug exploration found, which fails while the bug "
            "is present, and tests around each bug for what the bug or its fix may affect. Pass rate is over verified tests (skipped excluded). "
            "Tests run in Chromium."
        ),
    ]
    if o["skipped"]:
        blocks.append(
            _note(
                f"{o['skipped']} test(s) were skipped, not failed: a test around a bug is skipped when the page no longer offers one of its "
                "steps. See Skipped tests.",
                "blocked",
            )
        )
    blocks += [
        _h("Results by test type"),
        _chart(
            "regression-types",
            "columns",
            "Results by test type (latest run)",
            "Stacked columns for bug tests and tests around bugs: passed, failed and skipped.",
            ["Type", "Passed", "Failed", "Skipped"],
            [[k, by_kind[k]["passed"], by_kind[k]["failed"], by_kind[k]["skipped"]] for k in kinds],
            categories=kinds,
            series=[
                Series("Passed", [by_kind[k]["passed"] for k in kinds], "good"),
                Series("Failed", [by_kind[k]["failed"] for k in kinds], "critical"),
                Series("Skipped", [by_kind[k]["skipped"] for k in kinds], "neutral"),
            ],
            stacked=True,
        ),
        _table(
            "Results by test type (latest run)",
            ["Type", "Tests", "Passed", "Failed", "Skipped", "Pass rate", "Time"],
            [
                [
                    k,
                    sum(by_kind[k].values()),
                    by_kind[k]["passed"],
                    by_kind[k]["failed"],
                    by_kind[k]["skipped"],
                    _pct(by_kind[k]["passed"], by_kind[k]["passed"] + by_kind[k]["failed"]),
                    _secs(kind_ms[k]),
                ]
                for k in kinds
            ]
            + (
                [
                    [
                        "Total",
                        len(tests),
                        o["passed"],
                        o["failed"],
                        o["skipped"],
                        _pct(o["passed"], o["passed"] + o["failed"]),
                        _secs(latest_ms),
                    ]
                ]
                if kinds
                else []
            ),
        ),
        _h("Results by severity"),
        _chart(
            "regression-severity",
            "columns",
            "Results by the severity of the bug they guard (latest run)",
            "Stacked columns per severity: tests passed, failed and skipped.",
            ["Severity", "Passed", "Failed", "Skipped"],
            [[SEVERITY_NAME.get(k, "Unknown"), by_sev[k]["passed"], by_sev[k]["failed"], by_sev[k]["skipped"]] for k in sevs],
            categories=[SEVERITY_NAME.get(k, "Unknown") for k in sevs],
            series=[
                Series("Passed", [by_sev[k]["passed"] for k in sevs], "good"),
                Series("Failed", [by_sev[k]["failed"] for k in sevs], "critical"),
                Series("Skipped", [by_sev[k]["skipped"] for k in sevs], "neutral"),
            ],
            stacked=True,
        ),
        _h("Results per run"),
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
        _table(
            "Every regression run",
            ["Run", "Started", "Target", "Pack version", "Tests", "Passed", "Failed", "Flaky", "Skipped", "Pass rate"],
            [
                [
                    _run_link(r["id"]),
                    _date(r["startedAt"]),
                    run_targets(r),
                    (", ".join(v if len(p) == 1 else f"{t} {v}" for t, v in p.items()) if (p := r.get("packVersions")) else "—"),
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
        _h("Test coverage"),
        _p(
            "Coverage is the share of bugs found by exploration that have a regression test guarding them, and whether the tests around "
            "each bug pass too. AI-judged findings need review before they get a test."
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
        _table(
            "Defect traceability table",
            ["Defect", "Target", "Summary", "Severity", "Bug test", "Bug test result", "Tests around it", "Status"],
            [trace(d) for d in deterministic],
            collapsed=True,
        ),
        _h("Regression packs by target"),
        _table(
            "Regression packs (results from the latest regression run)",
            ["Target", "Version", "Defects", "Tests", "Passed", "Failed", "Skipped"],
            [
                [_target(t), m.version, m.versions[-1].defects, m.versions[-1].tests]
                + [sum(1 for x in tests if target_of_test(x["id"]) == t and x["outcome"] == k) for k in ("passed", "failed", "skipped")]
                for t, m in manifests.items()
            ],
        ),
        _h("Regression pack versions"),
        _p(
            "Each target has its own regression pack. A new version of a pack is created when defects are added to it, and when defects are retired because they and their "
            f"tests have {RETIRE_RULE}. The version before each change is archived. "
            "Retiring defects raises the first number, adding defects the second, and adding only tests around existing defects the third."
        ),
        _table(
            "Versions of each regression pack (newest first)",
            ["Target", "Version", "Created", "Change", "Defects added", "Defects retired", "Defects", "Tests", "Archive"],
            [
                [
                    _target(v.target),
                    v.version,
                    _date(v.created_at),
                    v.summary,
                    ", ".join("DEF-" + x.fingerprint.removeprefix("fp-").upper() for x in v.added) or "—",
                    ", ".join("DEF-" + x.fingerprint.removeprefix("fp-").upper() for x in v.retired) or "—",
                    v.defects,
                    v.tests,
                    v.archive.split("/")[-1] if v.archive else "Current version",
                ]
                for m in manifests.values()
                for v in reversed(m.versions)
            ],
        ),
        _h("Slowest tests"),
        _chart(
            "regression-slowest",
            "hbars",
            "Slowest 10 tests (seconds, latest run)",
            "The ten longest tests of the latest regression run.",
            ["Test", "Seconds"],
            [[name(t), round((t.get("durationMs") or 0) / 1000, 1)] for t in sorted(tests, key=lambda t: -(t.get("durationMs") or 0))[:10]],
            rows=[
                (name(t)[:60], round((t.get("durationMs") or 0) / 1000, 1))
                for t in sorted(tests, key=lambda t: -(t.get("durationMs") or 0))[:10]
            ],
        ),
        _h("Failed tests"),
        _table(
            "Failed tests (latest run)",
            ["Test", "Type", "Severity", "Failure"],
            [
                [name(t), kind(t), SEVERITY_NAME.get(severity_of.get(bug_of(t), ""), "—"), (t.get("error") or "")[:300]]
                for t in tests
                if t["outcome"] == "failed"
            ],
        ),
        _h("Skipped tests"),
        _table(
            "Skipped tests (latest run)",
            ["Test", "Type", "Reason"],
            [[name(t), kind(t), (t.get("error") or "Skipped")[:300]] for t in tests if t["outcome"] == "skipped"],
        ),
        _h("Tests"),
        _table(
            "Every regression test's latest result and history (oldest first)",
            ["Test", "Type", "Latest result", "Duration", "History"],
            [
                [
                    {"text": t["file"], "file": t["file"]},
                    kind(t),
                    f"{icon.get(t['outcome'], '')} {t['outcome'].capitalize()}",
                    f"{(t.get('durationMs') or 0) / 1000:.1f} s",
                    " ".join(icon.get(x, "?") for x in history[tid]),
                ]
                for tid, t in sorted(last.items())
            ],
            collapsed=True,
        ),
        _h("Environment"),
        _table(
            "Environment",
            ["Targets", "Pack", "Runs", "Tooling", "Browser"],
            [
                [
                    ", ".join(all_targets(runs)) or "—",
                    "tests/regression/found/<target>/ (one file per bug, one around it)",
                    f"{len(runs)} run(s), latest {_date(latest['startedAt']) if latest else '—'}",
                    "pytest, Playwright, allure-pytest, SQLite history",
                    "Chromium (Playwright), desktop viewport"
                    + ("; Demo Shop tests run its fixed version" if any(target_of_test(t["id"]) == "demo-shop" for t in tests) else ""),
                ]
            ],
        ),
    ]
    return blocks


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
    """Every test case: the regression pack's scripts (one per bug, with the tests around it) and the exploratory scenarios."""
    latest_result: dict[str, tuple[str, str, str | None]] = {}
    around: dict[str, list[dict[str, Any]]] = {}
    for r in regressions:
        for t in r["tests"]:
            if is_around(t):
                fp = around_of(t)
                if fp:
                    around.setdefault(fp, [])
                    around[fp] = [x for x in around[fp] if x["id"] != t["id"]] + [t]
            elif t.get("fingerprint"):
                latest_result[t["fingerprint"]] = (t["outcome"], r["id"], t.get("error"))
    scripted = [d for d in defects if d["regressionTest"]]
    latest_sessions: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    for run in explorations:
        for s in run["sessions"]:
            latest_sessions[s["charterId"]] = (run, s)

    cases: list[dict[str, Any]] = []  # id, title, pack, priority, result
    for d in scripted:
        outcome = latest_result.get(d["fingerprint"], ("not run", "", None))[0]
        cases.append(
            {
                "id": "TC-" + d["fingerprint"].removeprefix("fp-").upper(),
                "title": f"“{d['title']}” does not come back",
                "pack": "Regression pack",
                "priority": PRIORITY.get(d["severity"], "—").split(" ")[0],
                "result": outcome,
            }
        )
    order = list(charters)
    for cid in sorted(latest_sessions, key=lambda c: order.index(c) if c in order else 999):
        run, s = latest_sessions[cid]
        c = charters.get(cid, {"title": cid})
        cases.append(
            {
                "id": f"EX-{c.get('number', 0):02d}",
                "title": c["title"],
                "pack": c.get("category", "Exploratory"),
                "priority": "—",
                "result": session_outcome(run, s),
                "charter": cid,
            }
        )
    res = Counter(c["result"] for c in cases)
    packs = list(dict.fromkeys(c["pack"] for c in cases))
    by_pack = {p: Counter(c["result"] for c in cases if c["pack"] == p) for p in packs}
    all_steps = [st for d in scripted for st in d["steps"]] + [st for _, s in latest_sessions.values() for st in s["stepDetail"]]
    v = Counter(st["verdict"] or "not evaluated" for st in all_steps)
    names = {
        "passed": "Passed",
        "failed": "Failed",
        "incomplete": "Incomplete",
        "error": "Error",
        "not run": "Not run",
        "skipped": "Skipped",
    }

    blocks: list[dict[str, Any]] = [
        _kpis(
            ("Test cases", len(cases), f"{len(scripted)} regression · {len(latest_sessions)} exploratory"),
            ("Passed", res["passed"], ""),
            ("Failed", res["failed"], ""),
            ("Incomplete", res["incomplete"], "stuck or blocked: no result"),
            ("Errors", res["error"], ""),
            ("Not run", res["not run"], "regression tests not run yet"),
            ("Tests around bugs", sum(len(x) for x in around.values()), "inside each regression case"),
        ),
        _chart(
            "scenarios-results",
            "donut",
            "Test case outcomes",
            "Every test case's latest result: regression scripts at their latest regression run, exploratory scenarios at their latest session.",
            ["Result", "Test cases"],
            [[names.get(k, k), n] for k, n in res.items()],
            parts=[
                Series("Passed", [res["passed"]], "good"),
                Series("Failed", [res["failed"]], "critical"),
                Series("Incomplete", [res["incomplete"]], "warning"),
                Series("Error", [res["error"]], "serious"),
                Series("Not run", [res["not run"]], "neutral"),
            ],
            centre=_pct(res["passed"], res["passed"] + res["failed"]),
            centre_label="pass rate",
        ),
        _chart(
            "scenarios-by-pack",
            "columns",
            "Test cases by pack and result",
            "Stacked columns per pack: the regression pack, and the exploratory scenarios by category of approach.",
            ["Pack", "Passed", "Failed", "Incomplete", "Error", "Not run"],
            [
                [p, by_pack[p]["passed"], by_pack[p]["failed"], by_pack[p]["incomplete"], by_pack[p]["error"], by_pack[p]["not run"]]
                for p in packs
            ],
            categories=[p.split(" ")[0] for p in packs],
            series=[
                Series("Passed", [by_pack[p]["passed"] for p in packs], "good"),
                Series("Failed", [by_pack[p]["failed"] for p in packs], "critical"),
                Series("Incomplete", [by_pack[p]["incomplete"] for p in packs], "warning"),
                Series("Error", [by_pack[p]["error"] for p in packs], "serious"),
                Series("Not run", [by_pack[p]["not run"] for p in packs], "neutral"),
            ],
            stacked=True,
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
        _p(
            "Steps and expected results come from each test: a regression script replays the steps that revealed its bug and then checks the "
            'bug is gone; an exploratory scenario is the charter the AI agent explored, with the steps it chose. "Steps executed" is what '
            "the automation did, with each step's actual result. Long sessions show their first 25 steps; the session log has every step."
        ),
        _table(
            "Test case index",
            ["ID", "Test case", "Pack", "Priority", "Result"],
            [
                [{"text": c["id"], "anchor": c["id"].lower()}, c["title"], c["pack"], c["priority"], names.get(c["result"], c["result"])]
                for c in cases
            ],
            collapsed=True,
        ),
    ]
    if scripted:
        blocks.append(_h(f"Regression pack ({len(scripted)} test cases)"))
    for d in scripted:
        outcome, run_id, error = latest_result.get(d["fingerprint"], ("not run", "", None))
        final = {
            "index": len(d["steps"]) + 1,
            "description": f"Check: {CHECK_NAME.get(d['oracle'], d['oracle'])}",
            "code": "(bug_replay checks the page with the check that found the bug)",
            "expected": EXPECTED.get(d["oracle"], d["steps"][-1]["expected"] if d["steps"] else ""),
            "actual": {
                "passed": "As expected: the bug is not present.",
                "failed": f"Bug still present: {d['title']}",
                "not run": "Not run yet.",
            }.get(outcome, outcome),
            "verdict": {"passed": "as-expected", "failed": "unexpected"}.get(outcome, ""),
            "judgedBy": "regression run" if run_id else "",
        }
        near = around.get(d["fingerprint"], [])
        cid = "TC-" + d["fingerprint"].removeprefix("fp-").upper()
        blocks.append(
            {
                "type": "record",
                "level": 3,
                "anchor": cid.lower(),
                "title": f"{cid}: verify that “{d['title']}” does not come back",
                "badges": [[names.get(outcome, outcome), outcome]],
                "meta": [
                    f"Target: {_target(d['target'])}",
                    f"{PRIORITY.get(d['severity'], '—')} · @bug @{d['target']} @{d['severity']} @{d['oracle']} · {d['regressionTest']}",
                    f"Defect {d['id']} · precondition: start on {_path(d['steps'][0]['page'] if d['steps'] else d['url'])}, signed in to the storefront if it needs a password",
                ],
                "fields": [
                    ["Script", {"text": d["regressionTest"], "file": d["regressionTest"]}],
                    ["Target", _target(d["target"])],
                    ["Defect", d["id"]],
                    [
                        "Latest result",
                        {"passed": "✓ Passed", "failed": "✗ Failed", "not run": "Not run yet"}.get(outcome, outcome)
                        + (f" (run {run_id})" if run_id else ""),
                    ],
                ],
                "steps": {"columns": STEP_COLUMNS, "rows": _scenario_rows([*d["steps"], final])},
                "actual": final["actual"],
                "detail": error if outcome == "failed" else None,
                "items": {
                    "title": f"Tests around it ({len(near)})",
                    "list": [
                        f"{names.get(t['outcome'], t['outcome'])}: {re.sub(r'^.*— around: ', '', t['title'])}"
                        + (f" ({t['error'][:120]})" if t.get("error") and t["outcome"] != "passed" else "")
                        for t in near
                    ]
                    or ["Not run yet: they run with the regression pack."],
                },
            }
        )
    for pack in [p for p in packs if p != "Regression pack"]:
        in_pack = [c for c in cases if c["pack"] == pack]
        blocks.append(_h(f"{pack} ({len(in_pack)} test cases)"))
        for case in in_pack:
            run, s = latest_sessions[case["charter"]]
            c = charters.get(case["charter"], {"title": case["charter"], "area": "—", "mission": {}})
            m = c.get("mission", {})
            bugs = [f for f in run["findings"] if f["charterId"] == case["charter"]]
            blocks.append(
                {
                    "type": "record",
                    "level": 3,
                    "anchor": case["id"].lower(),
                    "title": f"{case['id']}: {c['title']}",
                    "badges": [[names[case["result"]], "blocked" if case["result"] == "incomplete" else case["result"]]],
                    "meta": [
                        f"Target: {_target(run['target'])}",
                        f"{c.get('category', '—')} · @{c.get('area', '—')} · technique: {c.get('technique', '—')}",
                        f"Run {run['id']} · {s['steps']} steps ({s['verdicts'].get('unexpected', 0)} unexpected) · stopped because: {s['stopReason'] or s['status']}",
                    ],
                    "fields": [
                        [
                            "Mission",
                            f"Explore {m.get('explore', '?')} with {m.get('with', '?')} to discover {m.get('discover', '?')}."
                            if m
                            else case["charter"],
                        ],
                        ["Technique", c.get("technique", "—")],
                        ["Run", _run_link(run["id"])],
                        ["Steps executed", f"{s['steps']} ({s['verdicts'].get('unexpected', 0)} unexpected)"],
                        ["Stopped because", s["stopReason"] or s["status"]],
                    ],
                    "steps": {"columns": STEP_COLUMNS, "rows": _scenario_rows(s["stepDetail"])},
                    "actual": (
                        f"{len(bugs)} bug(s) found: " + "; ".join(f["title"] for f in bugs)
                        if bugs
                        else (
                            "Stopped with an error: " + s["stopReason"]
                            if s["status"] == "error"
                            else "Not finished, so there is no result: " + s["stopReason"]
                            if not finished(s)
                            else "No bug found: every check passed."
                        )
                    ),
                }
            )
    if not cases:
        blocks.append(_p("No test cases yet: run an exploration first."))
    return blocks


def _defect_summary(
    defects: list[dict[str, Any]],
    explorations: list[dict[str, Any]],
    regressions: list[dict[str, Any]],
    charters: Mapping[str, dict[str, Any]],
    platform: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    open_ = [d for d in defects if d["status"].startswith("Open")]
    fixed = [d for d in defects if d["status"].startswith("Fixed")]
    review = [d for d in defects if d["status"] == "Needs review"]
    open_severe = [d for d in open_ if d["severity"] in ("sev-critical", "sev-high")]
    deterministic = [d for d in defects if d["deterministic"]]
    sev = Counter(d["severity"] for d in defects)
    by_check = Counter(CHECK_NAME.get(d["oracle"], d["oracle"]) for d in defects)
    latest_reg = regressions[-1] if regressions else None
    not_defects = {f["fingerprint"] for f in platform}
    reg_tests = [t for t in (latest_reg["tests"] if latest_reg else []) if (around_of(t) or t.get("fingerprint")) not in not_defects]
    bug_tests = [t for t in reg_tests if not is_around(t)]
    around_tests = [t for t in reg_tests if is_around(t)]
    latest_exp = explorations[-1] if explorations else None
    ran = {s["charterId"] for r in explorations for s in r["sessions"] if finished(s)}
    never_run = [c["title"] for cid, c in charters.items() if cid not in ran]
    total = len(latest_exp["sessions"]) if latest_exp else 0
    ended = sum(1 for s in latest_exp["sessions"] if finished(s)) if latest_exp else 0
    unfinished = (
        f"Only {ended} of {total} sessions in the latest exploration finished, so more defects may be hidden." if ended < total else ""
    )
    practice = bool(explorations) and all(r["target"] == PRACTICE_TARGET for r in explorations)
    flaky = latest_reg["summary"].get("flaky", 0) if latest_reg else 0

    if not explorations:
        verdict, tone = "No evidence yet", "skipped"
        verdict_note = "Run an exploration first."
    elif practice:
        verdict, tone = "Practice target", "skipped"
        verdict_note = (
            f"No release decision. Explorations test the version with planted bugs ({len(defects)} defect(s) found) and regression tests "
            f"run on the fixed version ({len(open_)} still open there), so together they show the tool works, not that one build is ready."
        )
    elif open_severe:
        verdict, tone = "Not ready to release", "failed"
        verdict_note = f"{len(open_severe)} open critical or high defect(s). {unfinished}".strip()
    elif ended * 2 < total:
        verdict, tone = "Not enough evidence", "blocked"
        verdict_note = f"{unfinished} {len(open_)} defect(s) are open."
    elif open_ or review or unfinished:
        verdict, tone = "Ready with risks", "blocked"
        verdict_note = (
            f"{len(open_)} open defect(s) of medium or low severity and {len(review)} AI-judged finding(s) to review. {unfinished}".strip()
        )
    else:
        verdict, tone = "Ready", "passed"
        verdict_note = "Every defect found has been fixed and verified by its regression test."

    gates = [
        ("No open Critical or High defects", f"{len(open_severe)} open", not open_severe),
        (
            "Every deterministic defect has a regression test",
            f"{sum(1 for d in deterministic if d['regressionTest'])}/{len(deterministic)}",
            all(d["regressionTest"] for d in deterministic),
        ),
        (
            "Bug tests pass (latest regression run)",
            f"{sum(1 for t in bug_tests if t['outcome'] == 'passed')}/{len(bug_tests)} passing" if latest_reg else "Not run",
            bool(latest_reg) and not any(t["outcome"] == "failed" for t in bug_tests),
        ),
        (
            "Tests around defects pass (latest regression run)",
            f"{sum(1 for t in around_tests if t['outcome'] == 'passed')}/{len(around_tests)} passing" if around_tests else "None run",
            not any(t["outcome"] == "failed" for t in around_tests),
        ),
        ("All AI-judged findings reviewed", f"{len(review)} to review", not review),
        ("Every approach for the target has finished a session", f"{len(ran & set(charters))}/{len(charters)}", not never_run),
        ("No flaky regression results", f"{flaky} flaky", not flaky),
        (
            "Every exploratory session finished (latest run)",
            f"{ended}/{total} finished" if latest_exp else "Not run",
            latest_exp is not None and ended == total,
        ),
    ]
    met = sum(1 for g in gates if g[2])

    # cumulative found and fixed over the runs, in time order
    events = sorted([(e["startedAt"], "run", e["id"]) for e in explorations + regressions], key=lambda x: _ts(x[0]))
    found_by: dict[str, str] = {d["fingerprint"]: d["firstSeenRun"] for d in defects}
    fixed_at: dict[str, str] = {}
    for d in defects:
        for _at, outcome, run_id in d["regressionResults"]:
            if outcome == "passed" and d["fingerprint"] not in fixed_at:
                fixed_at[d["fingerprint"]] = run_id
            elif outcome == "failed":
                fixed_at.pop(d["fingerprint"], None)
    fixed_at = {fp: run_id for fp, run_id in fixed_at.items() if any(d["fingerprint"] == fp for d in fixed)}
    seen_runs: list[str] = []
    found_line, fixed_line = [], []
    for _, _, run_id in events:
        seen_runs.append(run_id)
        found_line.append(sum(1 for r in found_by.values() if r in seen_runs))
        fixed_line.append(sum(1 for r in fixed_at.values() if r in seen_runs))
    labels = [f"Run {i + 1}" for i in range(len(events))]
    areas = list(dict.fromkeys(d["area"] for d in defects))
    sev_colour = {"sev-critical": "critical", "sev-high": "serious", "sev-medium": "warning", "sev-low": "neutral"}

    recs = []
    if open_severe:
        recs.append(f"Fix the {len(open_severe)} open critical/high defect(s) before release: {', '.join(d['id'] for d in open_severe)}.")
    if open_:
        recs.append(
            "Re-run the regression pack after each fix: a defect is closed only when its regression test, and the tests around it, pass."
        )
    if review:
        recs.append(
            f"Review the {len(review)} AI-judged finding(s): confirm or reject each, and add a deterministic check for confirmed ones."
        )
    if never_run:
        recs.append(
            f"Close the coverage gap: {len(never_run)} approach(es) have never finished a session ({', '.join(never_run[:4])}{'…' if len(never_run) > 4 else ''}). "
            "Schedule a full-depth exploration."
        )
    if flaky:
        recs.append(f"Stabilise or quarantine the {flaky} flaky test result(s) so the pack stays a reliable gate.")
    if any(d["oracle"] == "accessibility" for d in defects):
        recs.append("Add accessibility checks (axe) to component tests and include a manual screen-reader pass before release.")
    recs.append(
        "Keep exploration scheduled (for example nightly) so new behaviour is explored as it ships, and the regression pack grows with every bug found."
    )

    observations = []
    if review:
        observations.append(
            f"{len(review)} AI-judged finding(s) are listed as defects with status Needs review: they are not confirmed until a tester agrees."
        )
    if platform:
        observations.append(
            f"{len(platform)} console error(s) came only from Shopify's own scripts (analytics, wallets and login pages). They are not counted as "
            "defects: the store cannot change those scripts, and some errors appear because this tool blocks the analytics they send."
        )
    if latest_exp:
        early = [s for s in latest_exp["sessions"] if s["status"] not in ("completed", "error")]
        if early:
            observations.append(
                f"{len(early)} session(s) in the latest exploration ended before their step budget ({', '.join(sorted({s['status'] for s in early}))}): "
                "less of those approaches was explored."
            )
        unclear = sum(s["verdicts"].get("unclear", 0) for s in latest_exp["sessions"])
        if unclear:
            observations.append(
                f"{unclear} step(s) in the latest exploration had an unclear result: unusual behaviour no check reports as a bug "
                "(failed or slow requests, redirects). The agent follows these up as leads."
            )
    skipped = [t for t in around_tests if t["outcome"] == "skipped"]
    if skipped:
        observations.append(f"{len(skipped)} test(s) around defects were skipped because the page no longer offers one of their steps.")
    if not observations:
        observations.append("None.")

    targets = sorted({r["target"] for r in explorations})
    blocks: list[dict[str, Any]] = [
        {"type": "verdict", "text": f"{verdict}: {verdict_note}", "label": verdict, "tone": tone},
        _chart(
            "defects-gates",
            "segmented",
            "Quality gates",
            "How many of the quality gates for release are met.",
            ["Status", "Gates"],
            [["Met", met], ["Not met", len(gates) - met]],
            parts=[Series("Met", [met], "good"), Series("Not met", [len(gates) - met], "critical")],
        ),
        _table("Quality gates", ["Quality gate", "Actual", "Status"], [[g, actual, "Met" if ok else "Not met"] for g, actual, ok in gates]),
        _kpis(
            ("Defects raised", len(defects), f"{len(deterministic)} deterministic · {len(review)} AI-judged"),
            ("Critical", sev["sev-critical"], ""),
            ("High", sev["sev-high"], ""),
            ("Medium", sev["sev-medium"], ""),
            ("Low", sev["sev-low"], ""),
            ("Open", len(open_), f"{len(open_severe)} critical or high"),
            ("Fixed and verified", len(fixed), "regression test passes"),
            ("Needs review", len(review), "AI judgements"),
        ),
        _chart(
            "defects-severity",
            "hbars",
            "Defects by severity",
            "Number of defects at each severity, from critical to low.",
            ["Severity", "Defects"],
            [[SEVERITY_NAME[k], sev[k]] for k in SEVERITIES],
            rows=[(SEVERITY_NAME[k], sev[k]) for k in SEVERITIES],
        ),
        _table("Severity", ["Severity", "Count", "Meaning"], [[SEVERITY_NAME[k], sev[k], SEVERITY_MEANING[k]] for k in SEVERITIES]),
        _chart(
            "defects-by-area",
            "columns",
            "Defects by area and severity",
            "Stacked columns per area of the application: defects at each severity.",
            ["Area", *[SEVERITY_NAME[k] for k in SEVERITIES]],
            [[a, *[sum(1 for d in defects if d["area"] == a and d["severity"] == k) for k in SEVERITIES]] for a in areas],
            categories=areas,
            series=[
                Series(
                    SEVERITY_NAME[k],
                    [float(sum(1 for d in defects if d["area"] == a and d["severity"] == k)) for a in areas],
                    sev_colour[k],
                )
                for k in SEVERITIES
            ],
            stacked=True,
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
        _table(
            "Defect register",
            ["ID", "Target", "Title", "Severity", "Priority", "Area", "Found by", "Status"],
            [
                [
                    {"text": d["id"], "anchor": d["id"].lower()},
                    _target(d["target"]),
                    d["title"],
                    SEVERITY_NAME.get(d["severity"], d["severity"]),
                    PRIORITY.get(d["severity"], "—"),
                    d["area"],
                    CHECK_NAME.get(d["oracle"], d["oracle"]),
                    d["status"],
                ]
                for d in defects
            ],
        ),
        _h("Defect details"),
        _p(
            "Each defect is written to a defect-report standard (IEEE 829 / ISTQB): unique ID, summary, severity and priority, status, "
            "environment, steps to reproduce, expected and actual results, evidence, impact, possible cause, recommendation and acceptance "
            "criteria. A defect is closed only when its regression test has failed, now passes, and no later exploration has found it again."
        ),
    ]
    for d in defects:
        last_step = d["steps"][-1] if d["steps"] else None
        expected = EXPECTED.get(d["oracle"]) or (last_step["expected"] if last_step else "")
        status_tone = "passed" if d["status"].startswith("Fixed") else "skipped" if d["status"] == "Needs review" else "failed"
        near = sum(1 for r in regressions[-1:] for t in r["tests"] if around_of(t) == d["fingerprint"])
        blocks.append(
            {
                "type": "record",
                "level": 3,
                "anchor": d["id"].lower(),
                "title": f"{d['id']}: {d['title']}",
                "badges": [
                    [SEVERITY_NAME.get(d["severity"], d["severity"]), f"sev-{SEVERITY_NAME.get(d['severity'], '')}"],
                    [d["status"], status_tone],
                ],
                "fields": [
                    ["Target", _target(d["target"])],
                    ["Severity", SEVERITY_NAME.get(d["severity"], d["severity"])],
                    ["Priority (suggested)", PRIORITY.get(d["severity"], "—")],
                    ["Status", d["status"]],
                    ["Type", CHECK_NAME.get(d["oracle"], d["oracle"])],
                    ["Component / area", d["area"]],
                    [
                        "Detected by",
                        f"{CHECK_NAME.get(d['oracle'], d['oracle'])} ({'deterministic check' if d['deterministic'] else 'AI judgement, needs review'}), charter {d.get('charterId')}",
                    ],
                    ["Environment", f"Page {_path(d['url'])} of {_target(d['target'])}, Chromium (Playwright), desktop viewport"],
                    ["First found", f"{_date(d['firstSeenAt'])} in run {d['firstSeenRun']}"],
                    ["Last found", f"{_date(d['lastSeenAt'])} in run {d['lastSeenRun']} ({d['timesSeen']} run(s) in total)"],
                    [
                        "Reproducibility",
                        _reproducibility(d),
                    ],
                    ["Expected result", expected],
                    ["Actual result", d["detail"].split("\n\n")[0][:600]],
                    ["Regression test", {"text": d["regressionTest"], "file": d["regressionTest"]} if d["regressionTest"] else "None yet"],
                    ["Tests around it", f"{near} in the latest regression run" if near else "None run yet"],
                    *(
                        [["Regression pack", f"Retired in version {d['retired']}, after its regression tests kept passing"]]
                        if d["retired"]
                        else []
                    ),
                    ["Impact", IMPACT.get(_advice_key(d), IMPACT["ai-judge"])],
                    [
                        "Possible cause",
                        f"{POSSIBLE_CAUSE[_advice_key(d)]} {NOT_INVESTIGATED}"
                        if d["oracle"] in POSSIBLE_CAUSE
                        else "Not analysed: an AI judgement needs a tester to confirm the behaviour and find its cause.",
                    ],
                    ["Recommendation", RECOMMEND.get(_advice_key(d), RECOMMEND["ai-judge"])],
                    ["Acceptance criteria for closure", "; ".join(ACCEPTANCE.get(_advice_key(d), ACCEPTANCE["ai-judge"]))],
                ],
                "preconditions": f"Start on {_path(d['steps'][0]['page'] if d['steps'] else d['url'])} of {d['target']}, signed in to the storefront if it needs a password.",
                "steps": {
                    "columns": ["#", "Step to reproduce", "Expected result", "Actual result"],
                    "rows": [[st["index"], st["description"], st["expected"] or "—", st["actual"] or "—"] for st in d["steps"]]
                    or [[1, f"Open {_path(d['url'])}", expected, d["title"]]],
                },
                "detail": d["detail"][:3000],
                "detailLabel": f"{CHECK_NAME.get(d['oracle'], d['oracle'])} output",
                "acceptance": ACCEPTANCE.get(_advice_key(d), ACCEPTANCE["ai-judge"]),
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
    blocks += [
        _h("Observations (not defects)"),
        {"type": "list", "items": observations},
        _h("Recommendations"),
        {"type": "list", "items": recs},
        _h("Scope"),
        _table(
            "Scope",
            ["In scope", "Out of scope"],
            [
                [
                    f"Targets: {', '.join(targets) or '—'}. {len(ran & set(charters))} of {len(charters)} exploratory approaches run, in "
                    f"{len({c.get('category') for cid, c in charters.items() if cid in ran})} categories. Checks: "
                    + ", ".join(
                        CHECK_NAME[k]
                        for k in (
                            "http-5xx",
                            "page-errors",
                            "console-errors",
                            "broken-links",
                            "accessibility",
                            "cart-math",
                            "bank-math",
                            "ledger",
                        )
                    )
                    + ", plus AI judgement against the target's business rules. Every deterministic defect is guarded by a regression test and tests around it.",
                    " ".join(OUT_OF_SCOPE),
                ]
            ],
        ),
    ]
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
    if block["kind"] == "donut":
        return charts.donut(theme, t, d, a["parts"], a["centre"], a["centre_label"])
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
            elif t == "note":
                lines += [f"> {b['text']}", ""]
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
                if b.get("items"):
                    lines += [f"**{_md_escape(b['items']['title'])}**", ""] + [f"- {_md_escape(i)}" for i in b["items"]["list"]] + [""]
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
    from .config import CATEGORIES, ConfigError, list_targets, load_catalog, load_profile

    catalog, _ = load_catalog(root)
    charters = [
        {
            "id": c.id,
            "number": i + 1,
            "title": c.title,
            "area": c.area,
            "category": CATEGORIES[c.category],
            "technique": c.technique,
            "mission": c.mission.model_dump(by_alias=True),
        }
        for i, c in enumerate(catalog)
    ]
    areas: dict[str, list[str]] = {}
    for t in list_targets(root):
        try:
            areas[t] = load_profile(t, root, env).areas
        except ConfigError:
            pass
    return charters, areas


def generate(run_paths: list[Path], out: Path, root: Path, env: Mapping[str, str]) -> tuple[dict[str, dict[str, Any]], list[Path]]:
    """Reads the runs (plus out/data/history.json), writes each target's reports to out/<target>, and returns them and the files written."""
    from .regression import list_regression_tests

    history_file = out / "data" / "history.json"
    previous = json.loads(history_file.read_text(encoding="utf-8")) if history_file.is_file() else None
    history = load_history(run_paths, previous)
    charters, areas = catalog_and_areas(root, env)
    try:
        pack = [t.to_json() for t in list_regression_tests(root, env)]
    except Exception:  # noqa: BLE001 - reports still work without the live pack listing
        pack = []
    from .harvest import regression_pack_dir
    from .report_site import write_target_reports

    pack_dir, names = regression_pack_dir(root, env), target_names(root)
    reports = build_target_reports(history, charters, pack, areas, names, read_manifests(pack_dir))
    written = write_target_reports(reports, out, names, pack_dir)
    history_file.parent.mkdir(parents=True, exist_ok=True)
    portable = {**history, "explorations": [{**r, "dir": None} for r in history["explorations"]]}
    history_file.write_text(json.dumps(portable, indent=1, ensure_ascii=False), encoding="utf-8")
    written.append(history_file)
    return reports, written
