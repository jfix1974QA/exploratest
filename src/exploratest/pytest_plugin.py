"""
pytest plugin used when Exploratest lists or runs the regression pack (-p exploratest.pytest_plugin).
With --xt-report <file> it writes the collected tests (with --collect-only) or each test's outcome as JSON.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--xt-report", default=None, help="Exploratest: write the collected tests or their results to this JSON file")


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers", "bug(fingerprint, severity, oracle, target): a regression test generated from a bug found by exploration"
    )
    config.addinivalue_line("markers", "quarantine: an unstable regression test, not run by default")
    config.stash[_STATE] = {"items": {}, "results": {}, "errors": []}


_STATE = pytest.StashKey[dict[str, Any]]()


def _describe(item: pytest.Item) -> dict[str, Any]:
    bug = item.get_closest_marker("bug")
    kw = bug.kwargs if bug else {}
    module_bug = getattr(getattr(item, "module", None), "BUG", None)
    title = getattr(module_bug, "title", None)
    fp = kw.get("fingerprint")
    path, line, _ = item.location
    doc = (getattr(getattr(item, "module", None), "__doc__", None) or "").strip().splitlines()
    return {
        "id": item.nodeid,
        "file": Path(path).as_posix(),
        "line": (line or 0) + 1,
        "title": f"[{fp}] {title}" if fp and title else item.name,
        "suite": doc[0] if doc else "",
        "tags": [t for t in ["bug" if bug else None, kw.get("target"), kw.get("severity"), kw.get("oracle")] if t],
        "fingerprint": fp,
        "quarantined": item.get_closest_marker("quarantine") is not None,
    }


def pytest_collection_finish(session: pytest.Session) -> None:
    state = session.config.stash[_STATE]
    for item in session.items:
        state["items"][item.nodeid] = _describe(item)


def pytest_collectreport(report: pytest.CollectReport) -> None:
    if report.failed:
        # the collect report has no session; keep the text in a module-level list read at session finish
        _COLLECT_ERRORS.append(_ANSI.sub("", str(report.longrepr))[:4000])


_COLLECT_ERRORS: list[str] = []


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    _RESULTS.setdefault(report.nodeid, {"outcome": "passed", "durationMs": 0, "error": None})
    r = _RESULTS[report.nodeid]
    r["durationMs"] += int(report.duration * 1000)
    if report.failed:
        r["outcome"] = "failed"
        crash = getattr(report.longrepr, "reprcrash", None)
        message = getattr(crash, "message", None) or str(report.longrepr)
        r["error"] = r["error"] or _ANSI.sub("", message)[:4000]
    elif report.skipped and r["outcome"] == "passed":
        r["outcome"] = "skipped"
        r["error"] = None


_RESULTS: dict[str, dict[str, Any]] = {}


def pytest_sessionfinish(session: pytest.Session) -> None:
    out = session.config.getoption("--xt-report")
    if not out:
        return
    items = session.config.stash[_STATE]["items"]
    tests = [{**info, **_RESULTS[nid]} if nid in _RESULTS else info for nid, info in items.items()]
    Path(out).write_text(json.dumps({"tests": tests, "errors": _COLLECT_ERRORS}, indent=2), encoding="utf-8")
