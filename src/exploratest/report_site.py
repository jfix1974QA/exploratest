"""
The QA reports as a small static website: an index and one page per report, in the layout of the QA reports of the
shopify-automation project (KPI tiles, charts in cards, badges, folded tables, defect and test-case cards).

The same pages are published to GitHub Pages by CI (from reports/) and served by the web app at /qa-reports/.
They use one stylesheet (qa-reports.css) and no inline styles or scripts, so they work under the app's strict
Content-Security-Policy. Charts are the light and dark SVGs written by the Markdown writer, picked by colour scheme.
"""

from __future__ import annotations

import re
import shutil
from collections.abc import Mapping
from html import escape
from pathlib import Path
from typing import Any

from .config import target_label
from .reports import FILES, STEP_COLUMNS, write_markdown

REPO_URL = "https://github.com/jfix1974QA/exploratest"
PAGES = {
    "exploratory": "1-exploratory-execution-report.html",
    "regression": "2-regression-execution-report.html",
    "scenarios": "3-test-scripts-and-scenarios.html",
    "defects": "4-defect-and-qa-summary.html",
}
NAV = {
    "exploratory": "Exploratory execution",
    "regression": "Regression execution",
    "scenarios": "Test scripts & scenarios",
    "defects": "Defect & QA summary",
}
TITLES = {
    "exploratory": "Exploratory Automation Execution Report",
    "regression": "Regression Automation Execution Report",
    "scenarios": "Test Scripts and Scenarios",
    "defects": "Defect and QA Summary",
}
SUMMARY = {
    "exploratory": "AI exploratory sessions: execution, pass/fail statistics by approach category, coverage of the approaches, and the regression tests each run added.",
    "regression": "The regression pack: execution, pass/fail statistics for bug tests and the tests around each bug, by severity, defect traceability.",
    "scenarios": "Every test case, with its steps, expected results, the steps executed in the latest run and the actual results.",
    "defects": "Defects with severity, evidence, impact, possible cause and recommendations; quality gates and the release verdict.",
}
STATUS_COLUMNS = {"Result", "Status", "Latest result", "Bug test result"}
LONG_FIELDS = {
    "Expected result",
    "Actual result",
    "Impact",
    "Possible cause",
    "Recommendation",
    "Acceptance criteria for closure",
    "Mission",
}

CSS = """:root{
  --ink:#0b0b0b; --ink-2:#52514e; --good:#0a7d0a; --critical:#c62f2f; --blocked:#b04a14; --flaky:#8a5300;
  --s1:#1f6fcf; --bg:#f4f4f2; --header:#fbdce6; --card:#ffffff; --line:#e4e3df; --tab:#ffffff; --tab-line:#1d4ed8; --edge:#6b7280; --target:#edf5ff; --kpi:#e1eeff; --button-text:#ffffff}
@media (prefers-color-scheme:dark){:root{
  --ink:#f0efec; --ink-2:#c3c2b7; --good:#3fc93f; --critical:#f06b6b; --blocked:#f0915c; --flaky:#f2b84b;
  --s1:#6aa8f0; --bg:#121211; --header:#4a2030; --card:#1a1a19; --line:#2e2e2b; --tab:#111318; --tab-line:#8ab4f8; --edge:#8b93a1; --target:#172233; --kpi:#182d4a; --button-text:#0b1020}}
*{box-sizing:border-box} body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}
header.site{background:var(--header);border-bottom:1px solid var(--line)}
.bar{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;min-height:64px;max-width:1080px;margin:0 auto;padding:0 16px}
.brand{padding:8px 0;font-size:2.5rem;font-weight:700;line-height:1.2;color:var(--ink);text-decoration:none}
@media(min-width:640.1px){.brand{position:relative} .brand span{position:absolute;right:100%;margin-right:8px}}
.site nav{margin:0;font-size:1rem;line-height:1.5} .nav-list{display:flex;flex-wrap:wrap;gap:4px;list-style:none;margin:0;padding:0} .nav-list li{margin:0}
.nav-list a{display:inline-block;font-weight:700;padding:10px 16px;min-height:44px;text-decoration:none;border-radius:4px;color:var(--ink)}
fieldset{background:var(--card);border:1px solid var(--edge);border-radius:4px;padding:12px 16px 4px;margin:20px 0;font-size:1rem;line-height:1.5} legend{float:left;width:100%;font-weight:600;padding:0;margin-bottom:8px} legend + *{clear:both} /* floated: inside the box, as in the app */
.choice{display:flex;gap:10px;align-items:flex-start;margin:0 0 12px} .choice input{width:24px;height:24px;margin:2px 0 0;flex:none;accent-color:var(--tab-line)}
.choice .title{font-weight:600;display:block} .choice input:focus-visible{outline:3px solid var(--s1);outline-offset:2px}
.nav-list a[aria-current]{background:var(--tab);box-shadow:inset 0 -3px 0 var(--tab-line)}
main{max-width:1080px;margin:0 auto;padding:28px 16px 80px;overflow-wrap:break-word} h1{font-size:26px;margin:0 0 4px}
h2{font-size:19px;margin:36px 0 12px;padding-top:8px;border-top:1px solid var(--line)} h3{font-size:15px;margin:0}
.sub{font-size:1rem;line-height:1.5;overflow-wrap:anywhere} nav{display:flex;gap:14px;flex-wrap:wrap;margin:10px 0 0;font-size:13px}
.target{margin:16px 0;padding:12px 16px;background:var(--target);border:1px solid var(--edge);border-left:6px solid var(--tab-line);border-radius:4px;font-size:1.125rem;overflow-wrap:anywhere}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px;margin:20px 0;padding:0;list-style:none}
.kpi{background:var(--kpi);border:1px solid var(--line);border-radius:10px;padding:14px}
.kpi b{display:block;font-size:26px;line-height:1.2} .kpi b.word{font-size:17px;padding-top:6px} .kpi span{color:var(--ink-2);font-size:12px;display:block}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin:12px 0}
.links{display:flex;flex-wrap:wrap;gap:12px;margin:16px 0;padding:0;list-style:none} nav.links{font-size:14px}
.links a{display:inline-block;min-height:44px;padding:10px 20px;border:2px solid transparent;border-radius:4px;background:var(--tab-line);color:var(--button-text);font-weight:700;text-decoration:none} /* as the app's blue buttons */
.links a:hover{filter:brightness(1.1)}
.card > h2{border-top:0;margin-top:0;padding-top:0;font-size:16px}
.head{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:6px}
.viz img{display:block;max-width:100%;height:auto;margin:0 0 6px}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);margin:8px 0}
caption{text-align:left;font-weight:600;padding:6px 0;color:var(--ink)}
th,td{padding:7px 10px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:12px;color:var(--ink-2);font-weight:600} td.num{text-align:right;font-variant-numeric:tabular-nums}
tr.total td{font-weight:700}
.badge{display:inline-block;font-size:11px;font-weight:600;padding:1px 8px;border-radius:10px;border:1px solid currentColor;white-space:nowrap}
.passed{color:var(--good)} .failed{color:var(--critical)} .blocked{color:var(--blocked)} .flaky{color:var(--flaky)} .skipped{color:var(--ink-2)}
.sev-Critical{color:var(--critical)} .sev-High{color:var(--blocked)} .sev-Medium{color:var(--flaky)} .sev-Low{color:var(--ink-2)}
.note{margin:10px 0} .note b{font-weight:700}
pre{white-space:pre-wrap;word-break:break-word;background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:10px;font-size:12px;max-height:280px;overflow:auto}
code{font-family:ui-monospace,Consolas,monospace;font-size:12px;overflow-wrap:anywhere}
.shots{display:flex;gap:10px;flex-wrap:wrap} .shots figure{margin:0;max-width:320px}
.shots img{width:100%;border:1px solid var(--line);border-radius:6px} figcaption{font-size:12px;color:var(--ink-2)}
ol,ul{padding-left:20px;margin:6px 0} li{margin:2px 0} .muted{color:var(--ink-2);font-size:12px;margin:4px 0}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:8px 0} .grid2>*,.head>h3{min-width:0}
table.steps{table-layout:fixed} table.steps th:first-child{width:3em} table.steps th:last-child{width:9em} table.steps td{font-size:13px}
.card td,.long{overflow-wrap:anywhere}
.act{font-size:12px} .act .ok{color:var(--good)} .act .ko{color:var(--critical)} .act .unclear{color:var(--flaky)}
a{color:var(--s1)} details{margin:8px 0} details>summary{cursor:pointer;font-weight:600}
.verdict{border-top:0;margin-top:20px} .skip{position:absolute;left:-9999px} .skip:focus{left:16px;top:8px}
a:focus-visible,summary:focus-visible{outline:3px solid var(--s1);outline-offset:2px}
@media(max-width:1200px){th,td{padding:7px 6px} td .badge{white-space:normal}}
@media(max-width:1000px){main>table{display:block;overflow-x:auto}}
@media(max-width:760px){.grid2{grid-template-columns:minmax(0,1fr)} .steps td{min-width:7em} .steps td.num{min-width:0} table{display:block;overflow-x:auto} main{padding-top:20px;padding-bottom:60px} .kpis{grid-template-columns:repeat(2,1fr)}}
@media(min-width:640.1px) and (max-width:1200px){.bar,main{padding-left:72px}}
"""


def _breakable(text: str) -> str:
    """Escaped text whose very long words (URLs, long test inputs) may break anywhere, so they never widen a table."""
    return "".join(f'<span class="long">{escape(w)}</span>' if len(w) > 24 else escape(w) for w in re.split(r"(\s+)", text))


def _tone(text: str) -> str | None:
    """The badge colour for a result or status text, if it is one."""
    t = text.strip().lstrip("✓✗!–- ").lower()
    if t.startswith(("passed", "met", "guarded", "covered", "fixed", "yes", "as expected", "ready")):
        return "passed"
    if t.startswith(("failed", "not met", "not guarded", "open", "unexpected", "not ready")):
        return "failed"
    if t.startswith(("error", "blocked", "ready with risks")):
        return "blocked"
    if t.startswith(("flaky", "needs review", "unclear")):
        return "flaky"
    if t.startswith(("skipped", "not run", "none", "no evidence")):
        return "skipped"
    return None


def _kpi_tone(label: str, value: str = "") -> str:
    """The colour of a figure: none for a zero, so only real failures or risks stand out."""
    if value.strip() in ("0", "0/0", "0.0%"):
        return ""
    low = label.lower()
    for words, tone in (
        (("passed", "fixed"), "passed"),
        (("failed", "open", "critical"), "failed"),
        (("error", "high"), "blocked"),
        (("flaky", "medium", "review"), "flaky"),
        (("skipped", "not run", "low"), "skipped"),
    ):
        if any(w in low for w in words):
            return tone
    return ""


def _word(value: str) -> str:
    """The class for a tile whose value is words (a verdict), not a figure."""
    return "" if any(ch.isdigit() for ch in value[:3]) or value in ("—", "") else " word"


def _badge(text: str, tone: str | None) -> str:
    return f'<span class="badge {escape(tone or "skipped")}">{escape(text)}</span>'


class _Page:
    def __init__(self, out: Path, scripts: dict[str, str]) -> None:
        self.out, self.scripts = out, scripts

    def cell(self, c: Any, column: str = "") -> str:
        if isinstance(c, dict):
            text = str(c.get("text", ""))
            if c.get("anchor"):
                return f'<a href="#{escape(c["anchor"])}">{escape(text)}</a>'
            if c.get("file"):
                link = self.scripts.get(Path(c["file"]).name)
                return f'<a href="{escape(link)}"><code>{escape(text)}</code></a>' if link else f"<code>{escape(text)}</code>"
            if c.get("code"):
                return f"<code>{escape(text)}</code>"
            return escape(text)
        text = str(c)
        if column in STATUS_COLUMNS and _tone(text):
            return _badge(text, _tone(text))
        return _breakable(text)

    def table(self, b: dict[str, Any]) -> str:
        if not b["rows"]:
            return f'<p class="muted">{escape(b["caption"])}: none.</p>'
        head = "".join(f'<th scope="col">{escape(c)}</th>' for c in b["columns"])
        rows = []
        for r in b["rows"]:
            cls = ' class="total"' if r and r[0] == "Total" else ""
            cells = "".join(
                f'<td class="num">{self.cell(v, col)}</td>' if isinstance(v, int | float) else f"<td>{self.cell(v, col)}</td>"
                for v, col in zip(r, b["columns"], strict=False)
            )
            rows.append(f"<tr{cls}>{cells}</tr>")
        html = f"<table><caption>{escape(b['caption'])}</caption><thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>"
        if b.get("collapsed"):
            return f"<details><summary>{escape(b['caption'])}</summary>{html}</details>"
        return html

    def chart(self, b: dict[str, Any]) -> str:
        alt = escape(f"{b['title']}. {b['desc']}")
        data = self.table(
            {"caption": f"Data: {b['title']}", "columns": b["table"]["columns"], "rows": b["table"]["rows"], "collapsed": True}
        )
        return (
            '<div class="card viz"><picture>'
            f'<source media="(prefers-color-scheme: dark)" srcset="charts/{escape(b["name"])}-dark.svg">'
            f'<img src="charts/{escape(b["name"])}-light.svg" alt="{alt}" width="720">'
            f"</picture>{data}</div>"
        )

    def evidence(self, ev: dict[str, Any], title: str) -> str:
        shot = Path(ev["dir"]) / ev["screenshot"] if ev.get("dir") and ev.get("screenshot") else None
        target = self.out / "evidence" / f"{ev['fingerprint']}.png"
        if shot and shot.is_file() and not target.is_file():
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(shot, target)
        parts = ["<b>Evidence</b>"]
        if target.is_file():
            cap = f"Full-page screenshot taken when {title} was found"
            parts.append(
                f'<div class="shots"><figure><a href="evidence/{escape(ev["fingerprint"])}.png"><img loading="lazy" '
                f'src="evidence/{escape(ev["fingerprint"])}.png" alt="{escape(cap)}"></a><figcaption>{escape(cap)}</figcaption></figure></div>'
            )
        parts.append(
            f'<p class="muted">Further evidence in run {escape(str(ev.get("run")))}: Playwright trace ({escape(str(ev.get("trace") or "—"))}), '
            "network log (HAR), session log and the defect candidate report.</p>"
        )
        return "".join(parts)

    def record(self, b: dict[str, Any]) -> str:
        anchor = f' id="{escape(b["anchor"])}"' if b.get("anchor") else ""
        badges = "".join(_badge(t, tone) for t, tone in b.get("badges", []))
        out = [f'<div class="card"{anchor}><div class="head"><h3>{escape(b["title"])}</h3>{badges}</div>']
        out += [f'<p class="muted">{escape(m)}</p>' for m in b.get("meta", [])]
        steps = b.get("steps") or {"columns": [], "rows": []}
        fields = {k: v for k, v in b.get("fields", [])}
        if steps["columns"] == STEP_COLUMNS:  # a test case
            rows = steps["rows"]
            if "Mission" in fields:
                out.append(f"<p><b>Mission:</b> {self.cell(fields['Mission'])}</p>")
            # one row per step, like a spreadsheet: the step, what should happen, and what did
            verdicts = {"As expected": "Passed", "Unexpected": "Failed", "Unclear": "Unclear"}
            grid = []
            for r in rows:
                verdict = next((v for k, v in verdicts.items() if str(r[5]).startswith(k)), "Not evaluated")
                grid.append(
                    f'<tr><td class="num">{escape(str(r[0]))}</td><td>{escape(str(r[1]))}</td>'
                    f"<td>{escape(str(r[3]))}</td><td>{escape(str(r[4]))}</td><td>{_badge(verdict, _tone(verdict))}</td></tr>"
                )
            out.append(
                f'<table class="steps"><caption>Test steps and expected results ({len(rows)})</caption><thead><tr>'
                '<th scope="col">#</th><th scope="col">Test step</th><th scope="col">Expected result</th>'
                '<th scope="col">Actual result</th><th scope="col">Result</th></tr></thead>'
                f"<tbody>{''.join(grid)}</tbody></table>"
            )
            marks = {"As expected": ("ok", "✓"), "Unexpected": ("ko", "✗"), "Unclear": ("unclear", "?")}
            items = []
            for r in rows:
                cls, mark = next((v for k, v in marks.items() if str(r[5]).startswith(k)), ("muted", "·"))
                items.append(f'<li><span class="{cls}">{mark}</span> {self.cell(r[2])} <span class="muted">{escape(str(r[4]))}</span></li>')
            out.append(
                f'<details><summary>Playwright code run for each step ({len(rows)})</summary><ol class="act">{"".join(items)}</ol></details>'
            )
            if b.get("actual"):
                out.append(f"<p><b>Actual result:</b> {escape(b['actual'])}</p>")
            if b.get("detail"):
                out.append(f"<pre>{escape(b['detail'])}</pre>")
        else:  # a defect report
            short = [(k, v) for k, v in b.get("fields", []) if k not in LONG_FIELDS]
            cells = []
            for i in range(0, len(short), 2):
                pair = short[i : i + 2]
                row = "".join(f'<th scope="row">{escape(k)}</th><td>{self.cell(v)}</td>' for k, v in pair)
                cells.append(f"<tr>{row}{'<td></td><td></td>' if len(pair) == 1 else ''}</tr>")
            out.append(f"<table><tbody>{''.join(cells)}</tbody></table>")
            if b.get("preconditions"):
                out.append(f"<p><b>Preconditions:</b> {escape(b['preconditions'])}</p>")
            out.append(
                '<div class="grid2"><div><b>Steps to reproduce</b><ol>'
                + "".join(f"<li>{escape(str(r[1]))}</li>" for r in steps["rows"])
                + "</ol></div><div>"
                + f"<p><b>Expected:</b> {self.cell(fields.get('Expected result', '—'))}</p>"
                + f"<p><b>Actual:</b> {self.cell(fields.get('Actual result', '—'))}</p></div></div>"
            )
            if b.get("evidence"):
                out.append(self.evidence(b["evidence"], b["title"]))
            if b.get("detail"):
                out.append(f'<p class="muted">{escape(b.get("detailLabel", "Details"))}</p><pre>{escape(b["detail"])}</pre>')
            for k in ("Impact", "Possible cause", "Recommendation"):
                if k in fields:
                    out.append(f"<p><b>{escape(k)}:</b> {self.cell(fields[k])}</p>")
            if b.get("acceptance"):
                out.append(
                    "<b>Acceptance criteria for closure</b><ul>" + "".join(f"<li>{escape(a)}</li>" for a in b["acceptance"]) + "</ul>"
                )
        if b.get("items"):
            out.append(f"<b>{escape(b['items']['title'])}</b><ul>" + "".join(f"<li>{escape(i)}</li>" for i in b["items"]["list"]) + "</ul>")
        out.append("</div>")
        return "".join(out)

    def block(self, b: dict[str, Any]) -> str:
        t = b["type"]
        if t == "heading":
            level = min(max(b["level"], 2), 3)
            return f"<h{level}>{escape(b['text'])}</h{level}>"
        if t == "text":
            return f'<p class="muted">{escape(b["text"])}</p>'
        if t == "note":
            return f'<p class="note"><b class="{escape(b.get("tone") or "")}">{escape(b["text"].split(":")[0])}</b>{escape(b["text"][len(b["text"].split(":")[0]) :])}</p>'
        if t == "verdict":
            label = b.get("label") or b["text"]
            tone = b.get("tone") or _tone(label) or ""
            rest = b["text"][len(label) :].lstrip(": ")
            return f'<h2 class="verdict">QA verdict: <span class="{escape(tone)}">{escape(label)}</span></h2>' + (
                f"<p>{escape(rest)}</p>" if rest else ""
            )
        if t == "list":
            return "<ul>" + "".join(f"<li>{escape(i)}</li>" for i in b["items"]) + "</ul>"
        if t == "kpis":
            return (
                '<ul class="kpis">'
                + "".join(
                    f'<li class="kpi"><b class="{_kpi_tone(i["label"], i["value"])}{_word(i["value"])}">{escape(i["value"])}</b><span>{escape(i["label"])}</span>'
                    + (f"<span>{escape(i['note'])}</span>" if i["note"] else "")
                    + "</li>"
                    for i in b["items"]
                )
                + "</ul>"
            )
        if t == "chart":
            return self.chart(b)
        if t == "table":
            return self.table(b)
        if t == "record":
            return self.record(b)
        return ""


# The app's own header links (web/public/index.html), shown when the reports are opened in the app.
APP_LINKS = [
    ("/#/new", "New run"),
    ("/#/regression", "Regression pack"),
    ("/#/schedules", "Schedules"),
    ("/#/runs", "Runs"),
    ("/qa-reports/", "Reports"),
]


def _layout(title: str, top: str, body: str, back_link: str | None) -> str:
    """A page. top is what comes between its title and its contents."""
    # the app's name and logo, as in the app: back to the app there, to the project on GitHub Pages
    home = back_link or REPO_URL
    label = "Exploratest: back to the app" if back_link else "Exploratest on GitHub"
    items = "".join(
        f'<li><a href="{href}"{' aria-current="page"' if text == "Reports" else ""}>{text}</a></li>' for href, text in APP_LINKS
    )
    app_nav = f'<nav aria-label="Primary"><ul class="nav-list">{items}</ul></nav>' if back_link else ""
    brand = f'<header class="site"><div class="bar"><a class="brand" href="{escape(home)}" aria-label="{label}"><span aria-hidden="true">🧭</span> Exploratest</a>{app_nav}</div></header>'
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{escape(title)} · Exploratest QA reports</title>
<link rel="stylesheet" href="qa-reports.css">
</head>
<body>
<a class="skip" href="#content">Skip to the report</a>
{brand}
<main id="content">
<h1>{escape(title)}</h1>
{top}
{body}
</main>
</body>
</html>
"""


def _kpi(report: dict[str, Any], key: str, label: str) -> str:
    for b in report["reports"][key]:
        if b["type"] == "kpis":
            for i in b["items"]:
                if i["label"] == label:
                    return str(i["value"])
    return "—"


def _tiles(report: dict[str, Any]) -> str:
    """The key figures of a set of reports, for the index."""
    verdict = next((b for b in report["reports"]["defects"] if b["type"] == "verdict"), {"label": "—", "tone": ""})
    tiles = [
        ("Exploratory sessions", _kpi(report, "exploratory", "Sessions executed"), ""),
        ("Sessions finished", _kpi(report, "exploratory", "Sessions finished"), ""),
        ("Sessions finding bugs", _kpi(report, "exploratory", "Failed"), "failed"),
        ("Regression tests", _kpi(report, "regression", "Tests in the pack"), ""),
        ("Passed (latest regression run)", _kpi(report, "regression", "Passed"), "passed"),
        ("Failed (latest regression run)", _kpi(report, "regression", "Failed"), "failed"),
        ("Defects", _kpi(report, "defects", "Defects raised"), ""),
        ("Open defects", _kpi(report, "defects", "Open"), "failed"),
        ("QA verdict", verdict.get("label", "—"), verdict.get("tone", "")),
    ]
    return (
        '<ul class="kpis">'
        + "".join(
            f'<li class="kpi"><b class="{escape(tone if value != "0" else "")}{_word(value)}">{escape(value)}</b><span>{escape(label)}</span></li>'
            for label, value, tone in tiles
        )
        + "</ul>"
    )


def write_target_reports(
    reports: dict[str, dict[str, Any]],
    out: Path,
    names: Mapping[str, str],
    pack_dir: Path | None = None,
    back_link: str | None = None,
    links: dict[str, str] | None = None,
) -> list[Path]:
    """
    Writes each target's four reports to out/<target> (Markdown and HTML), and an index of the targets to out.
    names: every configured target's display name; one with no runs yet is listed without reports.
    """
    out.mkdir(parents=True, exist_ok=True)
    labels = {t: target_label(t, names) for t in reports}
    written = []
    for target, report in reports.items():
        written += write_markdown(report, out / target, pack_dir)
        written += write_site(report, out / target, back_link, target=labels[target])
    # The Target box of the app's Regression pack page. The page has no script: the stylesheet shows the chosen target's reports.
    every = {t: target_label(t, names) for t in dict.fromkeys([*reports, *names])}

    def runs(t: str) -> str:
        if t not in reports:
            return "No runs yet"
        counts = [(reports[t]["sources"]["explorations"], "exploration run"), (reports[t]["sources"]["regressions"], "regression run")]
        return ", ".join(f"{n} {what}{'' if n == 1 else 's'}" for n, what in counts)

    choices = "".join(
        f'<div class="choice"><input type="radio" name="target" id="target-{t}" value="{t}"{" checked" if i == 0 else ""}>'
        f'<label for="target-{t}"><span class="title">{escape(label)}</span>{runs(t)}</label></div>'
        for i, (t, label) in enumerate(every.items())
    )
    chosen = "".join(f"main:has(#target-{t}:checked) .for-{t}{{display:block}}\n" for t in every)
    cards = f"<fieldset><legend>Target</legend>{choices}</fieldset>" if every else ""
    cards += "".join(
        f'<section class="card for-target for-{t}"><h2><a href="{t}/index.html">{escape(labels[t])}</a></h2><ul class="links">'
        + "".join(f'<li><a href="{t}/{PAGES[k]}">{escape(NAV[k])}</a></li>' for k in PAGES)
        + f"</ul>{_tiles(report)}</section>"
        for t, report in reports.items()
    )
    none_yet = [target_label(t, names) for t in names if t not in reports]
    cards += "".join(
        f'<section class="card for-target for-{t}"><h2>{escape(label)}</h2><p class="muted">No runs yet, so there are no reports.</p></section>'
        for t, label in every.items()
        if t not in reports
    )
    for label, url in (links or {}).items():
        cards += f'<section class="card"><h2><a href="{escape(url)}">{escape(label)}</a></h2></section>'
    sub = "Each target has its own set of four reports. Choose a target to see its reports."
    # a browser too old for :has() shows every target's reports
    (out / "qa-reports.css").write_text(f"{CSS}@supports selector(:has(a)){{\n.for-target{{display:none}}\n{chosen}}}\n", encoding="utf-8")
    (out / "index.html").write_text(_layout("QA Reports", f'<div class="sub">{sub}</div>', cards, back_link), encoding="utf-8")
    lines = [
        "# QA reports",
        "",
        "Each target has its own set of four reports.",
        "",
        "| Target | " + " | ".join(NAV.values()) + " | QA verdict |",
    ]
    lines.append("|" + "---|" * (len(NAV) + 2))
    for t, report in reports.items():
        verdict = next((b["label"] for b in report["reports"]["defects"] if b["type"] == "verdict"), "—")
        lines.append(f"| [{labels[t]}]({t}/README.md) | " + " | ".join(f"[Open]({t}/{FILES[k]})" for k in NAV) + f" | {verdict} |")
    lines += [f"| {label} |" + " No runs yet |" + " |" * len(NAV) for label in none_yet]
    (out / "README.md").write_text("\n".join([*lines, ""]), encoding="utf-8")
    return [*written, out / "qa-reports.css", out / "index.html", out / "README.md"]


def write_site(
    report: dict[str, Any],
    out: Path,
    back_link: str | None = None,
    links: dict[str, str] | None = None,
    target: str | None = None,
) -> list[Path]:
    """
    Writes index.html, the four report pages and qa-reports.css to out. Charts, evidence and scripts are read from
    out/charts, out/evidence and out/scripts (written by write_markdown). back_link adds a link back to the web app;
    links (label → URL) are listed on the index, such as the Allure report. target
    (its name) is given when the index of every target is one folder up: each page links back to it.
    """
    out.mkdir(parents=True, exist_ok=True)
    # copies of the regression test scripts, by file name (the pack's files are found/<target>/test_x.py)
    scripts = {f.name: f"scripts/{f.name}" for f in (out / "scripts").glob("*.py")} if (out / "scripts").is_dir() else {}
    page = _Page(out, scripts)
    names = ", ".join(report.get("targets") or []) or "No runs yet"
    all_targets = '<a href="../index.html">All targets</a>' if target else ""
    tested = f'<p class="target">{"Target" if target else "Targets"}: <strong>{escape(names)}</strong></p>'

    def top(current: str) -> str:
        here = ' aria-current="page"' if current == "index" else ""
        return f'<nav class="links" aria-label="QA reports">{all_targets}<a href="index.html"{here}>Index</a></nav>\n{tested}'

    written = []
    css = out / "qa-reports.css"
    css.write_text(CSS, encoding="utf-8")
    written.append(css)
    for key, file in PAGES.items():
        body = "\n".join(page.block(b) for b in report["reports"][key])
        f = out / file
        f.write_text(_layout(TITLES[key], top(key), body, back_link), encoding="utf-8")
        written.append(f)

    cards = "".join(
        f'<div class="card"><h2><a href="{PAGES[k]}">{escape(NAV[k])}</a></h2><p class="muted">{escape(SUMMARY[k])}</p></div>'
        for k in PAGES
    )
    for label, url in (links or {}).items():
        cards += f'<div class="card"><h2><a href="{escape(url)}">{escape(label)}</a></h2></div>'
    body = _tiles(report) + cards
    index = out / "index.html"
    index.write_text(_layout("QA Reports", top("index"), body, back_link), encoding="utf-8")
    written.append(index)
    return written
