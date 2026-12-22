"""
Allure results for exploration runs. Each charter session becomes one Allure test: each of its steps is one turn
of the testing loop (analyse, generate, execute, evaluate, record), and each bug found is a failed step with the
screenshot attached. (Regression tests report to Allure
through allure-pytest.) Generate the report with: allure generate <out>/allure-results
"""

from __future__ import annotations

import hashlib
import json
import shutil
import uuid
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .config import PlannedCharter
    from .session import SessionResult

_ALLURE_SEVERITY = {"sev-critical": "blocker", "sev-high": "critical", "sev-medium": "normal", "sev-low": "minor"}
_ORDER = ["blocker", "critical", "normal", "minor", "trivial"]


def _attach(results: Path, source: Path, name: str, mime: str) -> dict | None:
    if not source.is_file():
        return None
    target = f"{uuid.uuid4()}-attachment{source.suffix}"
    shutil.copyfile(source, results / target)
    return {"name": name, "source": target, "type": mime}


def write_session_result(
    results: Path, out_dir: Path, target: str, charter: PlannedCharter, session: SessionResult, persona: str | None
) -> None:
    results.mkdir(parents=True, exist_ok=True)
    start = session.started_at_ms
    stop = start + session.duration_ms
    per_step = session.duration_ms // max(1, len(session.steps))
    found_after: dict[int, list] = {}
    for f in session.findings:
        found_after.setdefault(len(f.steps), []).append(f)

    def bug_steps(at: int, t: int) -> list[dict]:
        out = []
        for f in found_after.get(at, []):
            shot = _attach(results, out_dir / f.screenshot, "Screenshot", "image/png") if f.screenshot else None
            out.append(
                {
                    "name": f"🐞 {f.severity} {f.title} ({f.fingerprint})",
                    "status": "failed",
                    "stage": "finished",
                    "statusDetails": {"message": f.detail},
                    "start": t,
                    "stop": t,
                    "attachments": [shot] if shot else [],
                    "steps": [],
                }
            )
        return out

    steps = bug_steps(0, start)
    for i, s in enumerate(session.steps, start=1):
        t = start + i * per_step
        e = s.evaluation
        stages = [
            ("Analyse", s.opportunity, "passed"),
            ("State a hypothesis", s.hypothesis.statement if s.hypothesis else None, "passed"),
            ("Generate test action", f"{s.action.reason}\nExpected: {s.action.expected or '(not stated)'}", "passed"),
            ("Playwright executes", s.code + (f"\n{s.error}" if s.error else ""), "passed" if s.ok else "broken"),
            (
                "Evaluate results",
                f"{e.verdict} (judged by {e.by}): {e.actual}\n{e.reason}" if e else None,
                "failed" if e and e.verdict == "unexpected" else "skipped" if e and e.verdict == "unclear" else "passed",
            ),
        ]
        bugs = bug_steps(i, t)
        steps.append(
            {
                "name": f"{i}. {s.code}",
                "status": "broken" if not s.ok else "failed" if bugs else "passed",
                "stage": "finished",
                "statusDetails": {"message": s.action.reason + (f"\n{s.error}" if s.error else "")},
                "start": t - per_step,
                "stop": t,
                "attachments": [],
                "parameters": [
                    {"name": "expected", "value": s.action.expected or ""},
                    {"name": "actual", "value": e.actual if e else ""},
                    {"name": "verdict", "value": e.verdict if e else ""},
                ],
                "steps": [
                    {
                        "name": name,
                        "status": status,
                        "stage": "finished",
                        "statusDetails": {"message": text},
                        "start": t - per_step,
                        "stop": t,
                        "steps": [],
                    }
                    for name, text, status in stages
                    if text
                ]
                + [{"name": "Record findings", "status": "failed", "stage": "finished", "start": t, "stop": t, "steps": bugs}] * bool(bugs),
            }
        )

    severities = [_ALLURE_SEVERITY[f.severity] for f in session.findings]
    severity = min(severities, key=_ORDER.index) if severities else "normal"
    if session.status == "error":
        status, message = "broken", session.error or "session error"
    elif session.findings:
        status, message = "failed", f"{len(session.findings)} bug(s) found: " + "; ".join(f.title for f in session.findings)
    elif session.status in ("stuck", "blocked-captcha"):
        status, message = "skipped", f"Not finished ({session.status}, {len(session.steps)} steps): no result. {session.stop_reason}"
    else:
        status, message = "passed", f"No bugs found ({session.status}, {len(session.steps)} steps). {session.stop_reason}"
    full_name = f"exploration.{target}.{charter.id}"
    attachments = [
        a
        for a in [
            _attach(results, out_dir / session.trace, "Playwright trace", "application/zip"),
            _attach(results, out_dir / session.log, "Session log (stage by stage)", "text/plain") if session.log else None,
        ]
        if a
    ]
    result = {
        "uuid": str(uuid.uuid4()),
        "historyId": hashlib.md5(full_name.encode(), usedforsecurity=False).hexdigest(),
        "name": f"{charter.title} ({charter.id})",
        "fullName": full_name,
        "description": f"Explore {charter.mission.explore} with {charter.mission.with_} to discover {charter.mission.discover}.",
        "status": status,
        "statusDetails": {"message": message},
        "stage": "finished",
        "start": start,
        "stop": stop,
        "labels": [
            {"name": "parentSuite", "value": "Exploration"},
            {"name": "suite", "value": target},
            {"name": "feature", "value": charter.area},
            {"name": "story", "value": charter.title},
            {"name": "severity", "value": severity},
            {"name": "tag", "value": charter.technique},
            {"name": "tag", "value": f"decider:{session.decider}"},
            {"name": "framework", "value": "exploratest"},
            {"name": "language", "value": "python"},
        ],
        "parameters": [{"name": "persona", "value": persona or "none"}, {"name": "steps", "value": str(len(session.steps))}],
        "steps": steps,
        "attachments": attachments,
        "links": [],
    }
    (results / f"{result['uuid']}-result.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
