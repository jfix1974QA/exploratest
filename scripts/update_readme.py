"""
Exploratest README updater.

Runs in CI after every build on main. It:
  1. reads the results of Exploratest's own tests, the regression results (regression.json) and the exploration run,
  2. appends a record to qa/build-history.json (the portfolio feed),
  3. writes shields.io endpoint badges to qa-reports/badges/*.json,
  4. rewrites the marker sections of README.md.

Every input is optional: missing files produce "n/a" values instead of failing the build.
Run with: uv run python scripts/update_readme.py
"""

from __future__ import annotations

import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

env = os.environ
PATHS = {
    "readme": env.get("README_PATH", "README.md"),
    "regression": env.get("REGRESSION_RESULTS", "results/regression.json"),
    "summary": env.get("EXPLORE_SUMMARY", "exploratest-out/summary.json"),
    "explore": env.get("EXPLORE_RUN", "exploratest-out/run.json"),
    "suite": env.get("SUITE_RESULTS", "test-results"),
    "showcase": env.get("EXPLORE_SHOWCASE", "exploratest-out/showcase.json"),
    "history": env.get("BUILD_HISTORY", "qa/build-history.json"),
    "badges": env.get("BADGE_DIR", "qa-reports/badges"),
}
HISTORY_LIMIT = int(env.get("HISTORY_LIMIT", "100"))
TABLE_ROWS = int(env.get("TABLE_ROWS", "10"))


def read_json(path: str) -> Any:
    p = Path(path)
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except ValueError as err:
        print(f"⚠️  Could not parse {path}: {err}")
        return None


def write_json(path: str, data: Any) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def replace_section(doc: str, name: str, body: str) -> str:
    start, end = f"<!-- EXPLORATEST:{name}:START -->", f"<!-- EXPLORATEST:{name}:END -->"
    i, j = doc.find(start), doc.find(end)
    if i == -1 or j == -1 or j < i:
        raise SystemExit(f"README is missing the {name} markers")
    return doc[: i + len(start)] + "\n" + body.strip() + "\n" + doc[j:]


def suite_results(folder: str) -> dict[str, int] | None:
    """Exploratest's own tests in this build, counted from their Allure results (one file for each test)."""
    statuses = [r.get("status") for r in (read_json(str(f)) for f in sorted(Path(folder).glob("*-result.json"))) if r]
    if not statuses:
        return None
    ran = [s for s in statuses if s != "skipped"]
    return {"passed": ran.count("passed"), "total": len(ran)}


# who chose the steps of an exploration, so that rule-based runs are never presented as AI ones
EXPLORERS = {"claude": "Claude", "llm": "OpenAI", "heuristic": "Offline rules"}


def n(v: Any) -> str:
    return "n/a" if v is None else str(v)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # emoji on Windows consoles
    repo = env.get("GITHUB_REPOSITORY", "your-user/exploratest")
    owner, repo_name = repo.split("/", 1)
    server = env.get("GITHUB_SERVER_URL", "https://github.com")
    run = int(env.get("GITHUB_RUN_NUMBER", "0"))
    run_url = f"{server}/{repo}/actions/runs/{env['GITHUB_RUN_ID']}" if env.get("GITHUB_RUN_ID") else None

    reg = read_json(PATHS["regression"]) or {}
    s = reg.get("summary", {})
    passed, failed, flaky, skipped = (s.get(k, 0) for k in ("passed", "failed", "flaky", "skipped"))
    total = passed + failed + flaky + skipped
    executed = total - skipped
    pass_rate = round((passed + flaky) / executed * 100, 1) if executed else None
    duration = round(sum(t.get("durationMs", 0) for t in reg.get("tests", [])) / 1000)
    summary = read_json(PATHS["summary"]) or {}
    showcase = read_json(PATHS["showcase"])
    explored = read_json(PATHS["explore"]) or {}
    decider = explored.get("decider")
    steps = [x for s in explored.get("sessions", []) for x in s.get("steps", [])]
    if (
        decider in ("claude", "llm")
        and steps
        and not any(x.get("hypothesis") or (x.get("evaluation") or {}).get("by") == "ai" for x in steps)
    ):
        decider = "heuristic"  # the AI could not be reached, so the offline rules did every step

    record = {
        "run": run,
        "date": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "commit": env.get("GITHUB_SHA", "local")[:7],
        "branch": env.get("GITHUB_REF_NAME", "local"),
        "status": "failed" if env.get("BUILD_STATUS") == "failed" or failed > 0 else "passed",
        "tests": {
            "total": total,
            "passed": passed,
            "failed": failed,
            "flaky": flaky,
            "skipped": skipped,
            "passRate": pass_rate,
            "durationSec": duration,
        },
        "suite": suite_results(PATHS["suite"]),
        "exploration": {**{k: summary.get(k) for k in ("charters", "findings", "confirmed", "testsGenerated")}, "decider": decider},
        "reportUrl": f"{run_url}#artifacts" if run_url else None,
        "runUrl": run_url,
    }

    # build history (portfolio feed)
    history = [b for b in (read_json(PATHS["history"]) or []) if b.get("run") != run]
    history.insert(0, record)
    write_json(PATHS["history"], history[:HISTORY_LIMIT])

    # shields.io endpoint badges
    def color(ok: bool, warn: bool = False) -> str:
        return "brightgreen" if ok else "yellow" if warn else "red"

    write_json(
        f"{PATHS['badges']}/tests.json",
        {"schemaVersion": 1, "label": "regression", "message": f"{passed + flaky}/{executed} passed" if total else "pack empty",
         "color": color(failed == 0, flaky > 0) if total else "lightgrey"},
    )  # fmt: skip
    findings = record["exploration"]["findings"]
    write_json(
        f"{PATHS['badges']}/findings.json",
        {
            "schemaVersion": 1,
            "label": "exploration findings (last build)",
            "message": n(findings),
            "color": "orange" if findings else "blue",
        },
    )
    write_json(
        f"{PATHS['badges']}/generated.json",
        {
            "schemaVersion": 1,
            "label": "generated tests (last build)",
            "message": n(record["exploration"]["testsGenerated"]),
            "color": "8A2BE2",
        },
    )

    # README sections
    def icon(b: dict) -> str:
        return "✅ Passed" if b["status"] == "passed" else "❌ Failed"

    raw = f"https://raw.githubusercontent.com/{repo}/main/{PATHS['badges']}"

    def endpoint(file: str) -> str:
        return f"https://img.shields.io/endpoint?url={quote(f'{raw}/{file}', safe='')}"

    badges = "\n".join(
        [
            f"[![CI]({server}/{repo}/actions/workflows/ci.yml/badge.svg?branch=main)]({server}/{repo}/actions/workflows/ci.yml)",
            f"[![Regression]({endpoint('tests.json')})](qa-reports/README.md)",
            f"[![Exploration findings]({endpoint('findings.json')})]({server}/{repo}/actions)",
            f"[![Generated tests]({endpoint('generated.json')})](tests/regression)",
        ]
    )

    def own(b: dict) -> str:
        s = b.get("suite")
        return f"{s['passed']}/{s['total']}" if s else "n/a"

    def pack(b: dict) -> str:
        t = b["tests"]
        return f"{t['passed'] + t['flaky']}/{t['total'] - t['skipped']}" if t["total"] else "Pack empty"

    def explorer(b: dict) -> str:
        d = b["exploration"].get("decider")
        return EXPLORERS.get(d, d) if d else "n/a"

    e = record["exploration"]
    stats = f"""
| Latest build | Result | Exploratest's own tests | Regression pack | Explored by | Sessions | Findings | Regression tests generated |
|---|---|---|---|---|---|---|---|
| [#{run}]({run_url or "#"}) | {icon(record)} | {own(record)} | {pack(record)} | {explorer(record)} | {n(e["charters"])} | {n(e["findings"])} | {n(e["testsGenerated"])} |
"""
    rows = [
        f"| [#{b['run']}]({b.get('runUrl') or '#'}) | {b['date'][:16].replace('T', ' ')} | `{b['commit']}` | {icon(b)} | {own(b)} | {pack(b)} | "
        f"{explorer(b)} | {n(b['exploration'].get('findings'))} | {n(b['exploration'].get('testsGenerated'))} | [View]({b.get('reportUrl') or '#'}) |"
        for b in history[:TABLE_ROWS]
    ]
    builds = "\n".join(
        [
            "| Build | Date (UTC) | Commit | Result | Own tests | Regression pack | Explored by | Findings | Tests generated | Allure report |",
            "|---|---|---|---|---|---|---|---|---|---|",
            *rows,
            "",
            f"<sub>Showing the last {min(TABLE_ROWS, len(history))} of {len(history)} recorded builds. "
            "Full history: [`qa/build-history.json`](qa/build-history.json).</sub>",
        ]
    )

    readme = Path(PATHS["readme"]).read_text(encoding="utf-8")
    readme = replace_section(readme, "BADGES", badges)
    readme = replace_section(readme, "STATS", stats)
    readme = replace_section(readme, "BUILDS", builds)
    if showcase:
        c, f = showcase["charter"], showcase["finding"]
        meta = " · ".join(
            x
            for x in [
                c.get("persona") and f"Persona: `{c['persona']}`",
                c.get("budget") and f"Budget: {c['budget']}",
                c.get("oracles") and "Oracles: " + ", ".join(f"`{o}`" for o in c["oracles"]),
            ]
            if x
        )
        judge = "LLM judge, needs triage" if f.get("deterministic") is False else "deterministic"
        reasoning = "\n".join(showcase["reasoning"])
        example = f"""
**🧭 Charter** *(real example from build [#{run}]({run_url or "#"}))*
> Explore **{c["area"]}** with **{c["technique"]}** to discover **{c["goal"]}**.
{f"> {meta}" if meta else ""}

**🔍 Agent reasoning (abridged)**
```text
{reasoning}
```

**🐞 Finding**: `{f["severity"]}` · oracle `{f["oracle"]}` ({judge}) · fingerprint `{f["fingerprint"]}`
> {f["title"]}

**🧪 Generated regression test**
```python
{showcase["test"].strip()}
```
"""
        readme = replace_section(readme, "AI-EXAMPLE", example)
    readme = replace_section(
        readme,
        "UPDATED",
        f"<sub>Live sections last updated automatically by CI on {record['date']} (build #{run}, commit `{record['commit']}`).</sub>",
    )
    Path(PATHS["readme"]).write_text(readme, encoding="utf-8")
    print(f"✅ README updated for build #{run}: {record['status']}, {passed + flaky}/{executed} passed.")


if __name__ == "__main__":
    main()
