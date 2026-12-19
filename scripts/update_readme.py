"""
Exploratest README updater.

Runs in CI after every build on main. It:
  1. reads the regression results (regression.json) and the exploration summary/showcase,
  2. appends a record to docs/build-history.json (the portfolio feed),
  3. writes shields.io endpoint badges to docs/badges/*.json,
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
    "showcase": env.get("EXPLORE_SHOWCASE", "exploratest-out/showcase.json"),
    "history": env.get("BUILD_HISTORY", "docs/build-history.json"),
    "badges": env.get("BADGE_DIR", "docs/badges"),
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


def n(v: Any) -> str:
    return "n/a" if v is None else str(v)


def pct(v: Any) -> str:
    return "n/a" if v is None else f"{v}%"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # emoji on Windows consoles
    repo = env.get("GITHUB_REPOSITORY", "your-user/exploratest")
    owner, repo_name = repo.split("/", 1)
    server = env.get("GITHUB_SERVER_URL", "https://github.com")
    pages = env.get("PAGES_URL", f"https://{owner.lower()}.github.io/{repo_name}").rstrip("/")  # Pages hostnames are lowercase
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
        "exploration": {k: summary.get(k) for k in ("charters", "findings", "confirmed", "testsGenerated")},
        "reportUrl": f"{pages}/builds/{run}/" if run else None,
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
        {"schemaVersion": 1, "label": "regression", "message": f"{passed + flaky}/{executed} passed" if total else "no tests yet",
         "color": color(failed == 0, flaky > 0) if total else "lightgrey"},
    )  # fmt: skip
    findings = record["exploration"]["findings"]
    write_json(
        f"{PATHS['badges']}/findings.json",
        {"schemaVersion": 1, "label": "AI findings (last build)", "message": n(findings), "color": "orange" if findings else "blue"},
    )
    generated = sum(b["exploration"].get("testsGenerated") or 0 for b in history)
    write_json(
        f"{PATHS['badges']}/generated.json",
        {"schemaVersion": 1, "label": "AI-generated tests (total)", "message": str(generated), "color": "8A2BE2"},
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
            f"[![Regression]({endpoint('tests.json')})]({pages}/builds/latest/)",
            f"[![AI findings]({endpoint('findings.json')})]({server}/{repo}/actions)",
            f"[![AI-generated tests]({endpoint('generated.json')})](tests/regression)",
        ]
    )
    e, t = record["exploration"], record["tests"]
    stats = f"""
| Build | Result | Regression tests | Pass rate | Flaky | AI charters | AI findings | Tests generated | Duration | Allure report |
|---|---|---|---|---|---|---|---|---|---|
| [#{run}]({run_url or "#"}) | {icon(record)} | {t["passed"] + t["flaky"]}/{executed} | {pct(t["passRate"])} | {t["flaky"]} | {n(e["charters"])} | {n(e["findings"])} | {n(e["testsGenerated"])} | {t["durationSec"]}s | [View]({record["reportUrl"] or "#"}) |
"""
    rows = [
        f"| [#{b['run']}]({b.get('runUrl') or '#'}) | {b['date'][:16].replace('T', ' ')} | `{b['commit']}` | {icon(b)} | "
        f"{b['tests']['passed'] + b['tests']['flaky']}/{b['tests']['total'] - b['tests']['skipped']} | {pct(b['tests']['passRate'])} | "
        f"{n(b['exploration'].get('findings'))} | {n(b['exploration'].get('testsGenerated'))} | [View]({b.get('reportUrl') or '#'}) |"
        for b in history[:TABLE_ROWS]
    ]
    builds = "\n".join(
        [
            "| Build | Date (UTC) | Commit | Result | Tests passed | Pass rate | AI findings | Tests generated | Allure report |",
            "|---|---|---|---|---|---|---|---|---|",
            *rows,
            "",
            f"<sub>Showing the last {min(TABLE_ROWS, len(history))} of {len(history)} recorded builds. "
            "Full history: [`docs/build-history.json`](docs/build-history.json).</sub>",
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
