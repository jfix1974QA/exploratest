"""The README's live tables say who explored, and never present a rule-based run as an AI one."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]


def update(tmp: Path, decider: str | None) -> tuple[str, dict[str, Any], dict[str, Any]]:
    (tmp / "README.md").write_text((ROOT / "README.md").read_text(encoding="utf-8"), encoding="utf-8")
    (tmp / "test-results").mkdir()
    for n, status in enumerate(["passed", "passed", "failed", "skipped"]):
        (tmp / "test-results" / f"{n}-result.json").write_text(json.dumps({"status": status}), encoding="utf-8")
    if decider:
        (tmp / "exploratest-out").mkdir()
        (tmp / "exploratest-out/run.json").write_text(json.dumps({"decider": decider}), encoding="utf-8")
        summary = {"charters": 4, "findings": 3, "confirmed": 3, "testsGenerated": 3}
        (tmp / "exploratest-out/summary.json").write_text(json.dumps(summary), encoding="utf-8")
    env = {**os.environ, "GITHUB_REPOSITORY": "me/exploratest", "GITHUB_RUN_NUMBER": "7", "GITHUB_RUN_ID": "70"}
    subprocess.run([sys.executable, str(ROOT / "scripts/update_readme.py")], cwd=tmp, env=env, check=True, capture_output=True)
    build = json.loads((tmp / "qa/build-history.json").read_text(encoding="utf-8"))[0]
    badge = json.loads((tmp / "qa-reports/badges/generated.json").read_text(encoding="utf-8"))
    return (tmp / "README.md").read_text(encoding="utf-8"), build, badge


@pytest.mark.parametrize(("decider", "shown"), [("heuristic", "Offline rules"), ("claude", "Claude"), ("llm", "OpenAI"), (None, "n/a")])
def test_the_readme_says_who_explored(tmp_path: Path, decider: str | None, shown: str) -> None:
    readme, build, badge = update(tmp_path, decider)
    found = "3" if decider else "n/a"
    [latest] = [line for line in readme.splitlines() if line.startswith("| [#7](") and " UTC" not in line and "`" not in line]
    # own tests (skipped ones left out), an empty pack said plainly rather than as 0/0, and who chose the steps
    assert f"| 2/3 | Pack empty | {shown} |" in latest and latest.endswith(f"| {found} | {found} |")
    assert build["exploration"]["decider"] == decider and build["suite"] == {"passed": 2, "total": 3}
    assert badge["message"] == found and "AI" not in badge["label"]


def test_the_readme_gives_the_measured_comparison() -> None:
    root = Path(__file__).resolve().parents[2]
    result = json.loads((root / "qa" / "ai-benchmark.json").read_text(encoding="utf-8"))
    readme = (root / "README.md").read_text(encoding="utf-8")
    claude, rules = result["claude"], result["rules"]
    counts = [len(r["found"]) for r in rules]
    assert f"| **{len(claude['found'])}** | **{sum(counts) / len(counts):g} on average**, from {min(counts)} to {max(counts)} |" in readme
    assert f"| ${claude['usd']:.2f} ({claude['requests']} requests) | Free |" in readme
    for bug, label in (("B1", "total −£10.00)"), ("B2", "above 10"), ("B3", "About page")):
        row = next(line for line in readme.splitlines() if line.startswith("|") and label in line)
        assert f"In {sum(1 for r in rules if bug in r['found'])} of {len(rules)} runs" in row
        assert ("✅" in row) == (bug in claude["found"])
