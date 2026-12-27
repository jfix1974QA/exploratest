"""
The public, read-only demo of the web app (GitHub Pages).

  python scripts/build_demo.py build --out site     the site, from demo/, web/public/ and qa-reports/ (standard library only)
  python scripts/build_demo.py snapshot RUN...      takes the demo's data again from finished run folders, into demo/api/

A static site has no server, so demo/api/ holds the answers the app's server gave, and demo/demo.js hands them to the app.
Playwright traces and network recordings are never copied: they can hold passwords.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "demo" / "api"
SAFE_FILES = {".png", ".log", ".md"}
"""What a finding or a session can link to in the demo."""


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def without_recordings(value: Any) -> Any:
    """The same data without its links to traces and network recordings."""
    if isinstance(value, dict):
        return {k: without_recordings(v) for k, v in value.items() if k not in ("trace", "har")}
    return [without_recordings(v) for v in value] if isinstance(value, list) else value


def linked_files(result: dict[str, Any]) -> list[str]:
    paths = [f.get(k) for f in result["findings"] for k in ("screenshot", "candidate")] + [s.get("log") for s in result["sessions"]]
    return [p for p in paths if p and Path(p).suffix in SAFE_FILES]


def snapshot(runs: list[Path]) -> None:
    from exploratest.config import CATEGORIES, load_catalog, load_profile, plan_charters
    from exploratest.web.server import WebApp

    # Placeholders, so that every target shows as ready. Nothing is signed in to, and none of them is written out.
    env = {
        **os.environ,
        **{k: "demo" for k in ("SHOPIFY_STOREFRONT_PASSWORD", "PARABANK_USERNAME", "PARABANK_PASSWORD", "ANTHROPIC_API_KEY")},
    }
    env.pop("PARABANK_BASE_URL", None)
    app = WebApp(ROOT, runs[0].parent, ROOT / "web" / "public", env)
    shutil.rmtree(DATA, ignore_errors=True)
    targets = app.list_targets()
    write_json(DATA / "targets.json", targets)
    catalog, _ = load_catalog(ROOT)
    number = {c.id: i for i, c in enumerate(catalog, 1)}
    for target in (t["id"] for t in targets):
        plan = plan_charters(catalog, load_profile(target, ROOT, env), "full", [c.id for c in catalog])
        charters = [
            {
                "id": c.id, "number": number[c.id], "title": c.title, "area": c.area, "category": c.category,
                "categoryName": CATEGORIES[c.category], "technique": c.technique,
                "mission": c.mission.model_dump(by_alias=True), "priority": c.priority,
            }
            for c in plan
        ]  # fmt: skip
        write_json(DATA / f"charters-{target}.json", charters)
        write_json(DATA / f"test-pack-{target}.json", app.test_pack(target))
    write_json(DATA / "regression.json", app.regression_tests())
    write_json(DATA / "regression" / "packs.json", app.packs())
    write_json(DATA / "regression" / "archived.json", app.archived_tests())

    metas = []
    for run in runs:
        meta = app.read_meta(run.name)
        if meta is None:
            raise SystemExit(f"No such run: {run}")
        read = lambda name, run=run: json.loads((run / name).read_text(encoding="utf-8")) if (run / name).is_file() else None  # noqa: E731
        result, out = without_recordings(read("run.json")), DATA / "runs" / run.name
        metas.append(meta)
        write_json(out.with_suffix(".json"), {"meta": meta, "result": result, "regression": read("regression.json")})
        # the log without this computer's own folders
        log = re.sub(r"[A-Za-z]:\\Users\\[^\\]+\\", "", (run / "log.txt").read_text(encoding="utf-8"))
        write_json(out / "log.json", log.splitlines())
        for p in linked_files(result) if result else []:
            if (run / p).is_file():
                (out / "files" / p).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(run / p, out / "files" / p)
    write_json(DATA / "runs.json", sorted(metas, key=lambda m: m["id"], reverse=True))
    print(f"{len(metas)} runs and {len(targets)} targets saved in {DATA.relative_to(ROOT)}")


def swap(text: str, old: str, new: str) -> str:
    """Replaces every old. Stops when there is none, so a change to the app can never break the demo unnoticed."""
    if old not in text:
        raise SystemExit(f"The demo expects {old!r}, which is no longer there. Update scripts/build_demo.py.")
    return text.replace(old, new)


BANNER = (
    '<div class="demo-banner" role="region" aria-label="About this demo"><p class="wrap"><strong>Read-only demo.</strong> '
    "These are real results, but you cannot start or change anything here. "
    '<a href="{base}how-to-use.html">How to use this demo</a></p></div>'
)
NAV = [("index.html#/new", "New run"), ("index.html#/regression", "Regression pack"), ("index.html#/schedules", "Schedules"),
       ("index.html#/runs", "Runs"), ("qa-reports/index.html", "Reports"), ("how-to-use.html", "How to use")]  # fmt: skip


def build(out: Path) -> None:
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(ROOT / "web" / "public", out)
    shutil.copytree(DATA, out / "api")
    for name in ("demo.js", "demo.css", "schedules.json"):
        shutil.copyfile(ROOT / "demo" / name, out / name)
    shutil.copytree(ROOT / "qa-reports", out / "qa-reports", ignore=shutil.ignore_patterns("data", "badges", "*.md"))
    for z in (ROOT / "tests" / "regression" / "archive").glob("*/*.zip"):
        target = out / "api" / "regression" / "archive" / z.parent.name / z.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(z, target)

    # The site is served from a folder (/exploratest/), so the app's addresses become relative.
    app = (out / "app.js").read_text(encoding="utf-8")
    app = swap(swap(app, "/api/", "api/"), "'/qa-reports/'", "'qa-reports/index.html'")
    (out / "app.js").write_text(app, encoding="utf-8", newline="\n")

    index = (out / "index.html").read_text(encoding="utf-8")
    for old, new in [
        ('"/favicon.svg"', '"favicon.svg"'),
        ('<link rel="stylesheet" href="/styles.css">', '<link rel="stylesheet" href="styles.css">\n    <link rel="stylesheet" href="demo.css">'),
        ('<script type="module" src="/app.js">', '<script src="demo.js"></script>\n    <script type="module" src="app.js">'),
        ('<li><a href="/qa-reports/">Reports</a></li>', '<li><a href="qa-reports/index.html">Reports</a></li>\n            <li><a href="how-to-use.html">How to use</a></li>'),
        ("<title>Exploratest</title>", '<title>Exploratest demo</title>\n    <meta name="description" content="Read-only demo of Exploratest, an agentic AI exploratory testing framework.">'),
        ("</header>", "</header>\n    " + BANNER.format(base="")),
    ]:  # fmt: skip
        index = swap(index, old, new)
    (out / "index.html").write_text(index, encoding="utf-8", newline="\n")

    # The instructions share the app's header and footer.
    guide = (ROOT / "demo" / "how-to-use.html").read_text(encoding="utf-8")
    page = re.sub(
        r'<main id="main".*?</main>', lambda _: f'<main id="main" class="wrap guide" tabindex="-1">\n{guide}</main>', index, flags=re.S
    )
    page = re.sub(r"\s*<script.*?</script>", "", page)
    page = swap(
        swap(page, 'href="#/', 'href="index.html#/'), "<title>Exploratest demo</title>", "<title>How to use · Exploratest demo</title>"
    )
    page = swap(page, '<li><a href="how-to-use.html">', '<li><a href="how-to-use.html" aria-current="page">')
    page = swap(page, "    " + BANNER.format(base="") + "\n", "")
    (out / "how-to-use.html").write_text(page, encoding="utf-8", newline="\n")

    # The reports get the app's menu.
    for f in (out / "qa-reports").rglob("*.html"):
        base = "../" * len(f.relative_to(out).parent.parts)
        links = "".join(
            f'<li><a href="{base}{href}"{" aria-current='page'" if name == "Reports" else ""}>{name}</a></li>' for href, name in NAV
        )
        menu = f'<nav aria-label="Primary"><ul class="nav-list">{links}</ul></nav></div></header>'
        text = swap(f.read_text(encoding="utf-8"), "</div></header>", menu)
        text = swap(
            text,
            'class="brand" href="https://github.com/jfix1974QA/exploratest" aria-label="Exploratest on GitHub"',
            f'class="brand" href="{base}index.html" aria-label="Exploratest: back to the demo"',
        )
        f.write_text(text, encoding="utf-8", newline="\n")
    (out / ".nojekyll").touch()
    files = [f for f in out.rglob("*") if f.is_file()]
    print(f"{len(files)} files, {sum(f.stat().st_size for f in files) / 1e6:.0f} MB in {out}")


def main() -> None:
    parser = argparse.ArgumentParser(description="The public, read-only demo of the web app")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build").add_argument("--out", type=Path, default=Path("site"))
    commands.add_parser("snapshot").add_argument("runs", nargs="+", type=Path)
    args = parser.parse_args()
    if args.command == "build":
        build(args.out)
    else:
        snapshot(args.runs)


if __name__ == "__main__":
    main()
