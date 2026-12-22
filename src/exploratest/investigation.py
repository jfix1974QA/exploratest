"""
What the agent senses and does between actions, beyond the page itself:

- reads the application state behind the page (cookies, storage, and the target's state endpoints such as /cart.js);
- records network and console evidence for every step;
- identifies risks on the page and unusual behaviour after a step;
- keeps leads: unusual behaviour worth investigating next;
- writes a defect candidate report, with reproduction steps and evidence, for every problem found.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

from playwright.sync_api import ConsoleMessage, Page, Request
from playwright.sync_api import Error as PlaywrightError

from .models import AppState, Evaluation, Fill, Finding, Observation, Step

SLOW_MS = 3000
"""A request slower than this is unusual behaviour worth a look."""
MAX_EVIDENCE = 40
"""Most network and console lines kept for one step."""
LEAD_TRIES = 2
"""Steps the agent spends following up one lead."""
MAX_LEADS = 3


def _path(url: str) -> str:
    try:
        return urlsplit(url).path or "/"
    except ValueError:
        return url


# ── application state ─────────────────────────────────────────────────────────────────────────────────────────────


def _money(cents: Any) -> str:
    return f"{cents / 100:.2f}" if isinstance(cents, int | float) else str(cents)


def summarise_state(name: str, data: Any) -> str:
    """One line for a piece of application data: a cart in Shopify's /cart.js shape, or compact JSON."""
    if isinstance(data, dict) and "item_count" in data and "total_price" in data:
        n = data["item_count"]
        lines = len(data.get("items") or [])
        subtotal = data.get("items_subtotal_price", data["total_price"])
        return f"{n} item(s) in {lines} line(s), subtotal {_money(subtotal)}, total {_money(data['total_price'])}"
    text = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    return text if len(text) <= 200 else text[:199] + "…"


def read_state(page: Page, paths: dict[str, str]) -> AppState:
    """The state behind the page. Cookie values are never read: they can hold session tokens."""
    try:
        cookies = sorted({c["name"] for c in page.context.cookies()})
    except PlaywrightError:
        cookies = []
    try:
        storage = sorted(page.evaluate("() => { try { return Object.keys(localStorage) } catch { return [] } }"))
    except PlaywrightError:
        storage = []
    data: dict[str, str] = {}
    for name, path in paths.items():
        try:
            res = page.request.get(urljoin(page.url, path), headers={"accept": "application/json"})
            data[name] = summarise_state(name, res.json()) if res.ok else f"unavailable (HTTP {res.status})"
        except (PlaywrightError, ValueError) as err:
            data[name] = f"unavailable ({str(err).splitlines()[0][:80]})"
    return AppState(cookies=cookies, storage=storage, data=data)


def state_changes(before: AppState | None, after: AppState | None) -> list[str]:
    if before is None or after is None:
        return []
    out = []
    for name in sorted(set(before.data) | set(after.data)):
        a, b = before.data.get(name), after.data.get(name)
        if a != b:
            out.append(f"{name} changed: {a or 'nothing'} → {b or 'nothing'}")
    added, removed = set(after.cookies) - set(before.cookies), set(before.cookies) - set(after.cookies)
    if added:
        out.append(f"cookies set: {', '.join(sorted(added))}")
    if removed:
        out.append(f"cookies removed: {', '.join(sorted(removed))}")
    return out


# ── evidence ──────────────────────────────────────────────────────────────────────────────────────────────────────


@dataclass
class _Entry:
    step: int
    text: str
    signal: str | None = None
    """Set when the entry is unusual behaviour."""


@dataclass
class EvidenceRecorder:
    """Network and console activity, tagged with the step it happened in."""

    is_allowed_host: Callable[[str], bool]
    step: int = 0
    network: list[_Entry] = field(default_factory=list)
    console: list[_Entry] = field(default_factory=list)

    def attach(self, page: Page) -> None:
        page.on("requestfinished", self._finished)
        page.on("requestfailed", self._failed)
        page.on("console", self._console)
        page.on("pageerror", lambda err: self.console.append(_Entry(self.step, f"[page error] {err.name or 'Error'}: {err.message}")))

    def _finished(self, req: Request) -> None:
        if not self.is_allowed_host(req.url):
            return
        try:
            res = req.response()
            status = res.status if res else 0
            ms = int(req.timing.get("responseEnd", -1))
        except PlaywrightError:
            status, ms = 0, -1
        timing = f" {ms} ms" if ms >= 0 else ""
        text = f"{req.method} {_path(req.url)} → {status}{timing}"
        signal = None
        if 400 <= status < 500 and not _path(req.url).endswith("favicon.ico"):
            signal = f"{req.method} {_path(req.url)} answered {status}"
        elif ms >= SLOW_MS:
            signal = f"{req.method} {_path(req.url)} was slow ({ms / 1000:.1f} s)"
        self.network.append(_Entry(self.step, text, signal))

    def _failed(self, req: Request) -> None:
        if not self.is_allowed_host(req.url):
            return
        reason = req.failure or "failed"
        # Requests stopped by the host guard or by a page navigating away are not the application's fault.
        quiet = "ERR_ABORTED" in reason or "ERR_BLOCKED" in reason
        self.network.append(
            _Entry(
                self.step,
                f"{req.method} {_path(req.url)} ✗ {reason}",
                None if quiet else f"{req.method} {_path(req.url)} failed ({reason})",
            )
        )

    def _console(self, msg: ConsoleMessage) -> None:
        if msg.type not in ("error", "warning"):
            return
        text = msg.text[:300]
        signal = f"console {msg.type}: {text[:120]}" if msg.type == "warning" else None  # errors are the console oracle's
        self.console.append(_Entry(self.step, f"[{msg.type}] {text}", signal))

    def for_step(self, step: int) -> tuple[list[str], list[str]]:
        """Network and console lines of one step (and the page load before step 1)."""
        net = [e.text for e in self.network if e.step == step][-MAX_EVIDENCE:]
        con = [e.text for e in self.console if e.step == step][-MAX_EVIDENCE:]
        return net, con

    def signals(self, step: int) -> list[str]:
        return list(dict.fromkeys(e.signal for e in [*self.network, *self.console] if e.step == step and e.signal))


# ── risks, unusual behaviour and leads ────────────────────────────────────────────────────────────────────────────

_RISKY = [
    (re.compile(r"quantit|qty|amount", re.I), "quantity or amount input: boundary values and totals"),
    (re.compile(r"discount|coupon|promo|voucher|gift", re.I), "discount entry: stale or stacked discounts, totals"),
    (re.compile(r"e-?mail", re.I), "email input: validation and injection"),
    (re.compile(r"password|passcode", re.I), "password field: authentication (never enter real passwords)"),
    (re.compile(r"card|payment|pay\b|cvv|iban", re.I), "payment control: test mode only, duplicate charges"),
    (re.compile(r"checkout|place order|buy now|confirm order|pay now", re.I), "order placement: duplicate orders, lost data"),
    (re.compile(r"remove|delete|empty|clear", re.I), "destructive action: state consistency afterwards"),
    (re.compile(r"search", re.I), "search: unusual queries, empty results"),
]
_MONEY = re.compile(r"[£$€]\s?\d")


def page_risks(obs: Observation) -> list[str]:
    """Risky areas on the page, as a tester would note them before choosing what to try."""
    out: dict[str, None] = {}
    for el in obs.elements:
        label = f"{el.name} {el.input_type or ''}"
        for pattern, risk in _RISKY:
            if pattern.search(label):
                out[f'{risk} ("{el.name or el.input_type or el.role}")'] = None
                break
    if _MONEY.search(obs.text) and any(e.role in ("spinbutton", "textbox") for e in obs.elements):
        out["prices shown next to editable inputs: calculation integrity"] = None
    return list(out)[:6]


def unusual_behaviour(
    step: Step, evaluation: Evaluation | None, signals: list[str], changes: list[str], reported: bool = False
) -> list[str]:
    """
    What looked unusual about a step and is not yet reported as a problem: the evaluation's verdict and the signals
    the browser reported. A problem a check reported is already a defect candidate, so it is not a lead.
    """
    out = list(signals)
    judged = evaluation is not None and evaluation.verdict != "as-expected" and step.ok and not reported
    if judged and evaluation is not None and evaluation.actual != "; ".join(signals):
        out.insert(0, f"{evaluation.verdict}: {evaluation.actual}")
    if any(c.startswith("cart changed") for c in changes) and step.action.type in ("goto", "back"):
        out.append("the basket changed on navigation alone: " + next(c for c in changes if c.startswith("cart changed")))
    return out


@dataclass
class Lead:
    """Unusual behaviour worth investigating next."""

    reason: str
    path: str
    field: str | None
    """The input to vary, when the behaviour followed a form entry."""
    tries_left: int = LEAD_TRIES


def lead_from(step: Step, history: list[Step], unusual: list[str]) -> Lead | None:
    """A lead to follow up: the field whose value led to the unusual behaviour, on the page where it happened."""
    if not unusual:
        return None
    page = _path(step.url_before)
    fill = step.action if isinstance(step.action, Fill) else None
    if fill is None:  # a submit: the field filled last on this page
        fill = next((s.action for s in reversed(history[:-1]) if isinstance(s.action, Fill) and _path(s.url_before) == page), None)
    name = None
    if fill is not None:
        # The field's accessible name, read from the step's replayable locator (refs change between page loads).
        code = next((s.code for s in history if s.action is fill), step.code if step.action is fill else "")
        found = re.findall(r'name="((?:[^"\\]|\\.)*)"', code)
        name = found[-1] if found else None
    return Lead(reason=unusual[0], path=page, field=name)


def add_lead(leads: list[Lead], lead: Lead | None) -> list[Lead]:
    if lead is None or any(lead.path == ld.path and lead.field == ld.field for ld in leads):
        return leads
    return [*leads, lead][-MAX_LEADS:]


def take_lead(leads: list[Lead], obs: Observation) -> tuple[Lead | None, list[Lead]]:
    """The lead to follow on this page, if any; its tries are counted down, and used-up leads are dropped."""
    here = _path(obs.url)
    names = {e.name for e in obs.elements}
    lead = next((ld for ld in leads if ld.path == here and (ld.field is None or ld.field in names)), None)
    if lead is None:
        return None, leads
    rest = [ld for ld in leads if ld is not lead]
    used = Lead(lead.reason, lead.path, lead.field, lead.tries_left - 1)
    return lead, ([*rest, used] if used.tries_left > 0 else rest)


# ── defect candidates ─────────────────────────────────────────────────────────────────────────────────────────────


def _md(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def defect_candidate(f: Finding, target: str, session_files: dict[str, str]) -> str:
    """A defect candidate report in Markdown: what a tester would file, ready for triage."""
    from .reports import describe_step

    sev = {"sev-critical": "Critical", "sev-high": "High", "sev-medium": "Medium", "sev-low": "Low"}[f.severity]
    idea = f.steps[-1].hypothesis if f.steps else None
    lines = [
        f"# Defect candidate: {f.title}",
        "",
        "| Field | Value |",
        "|---|---|",
        f"| **ID** | {f.fingerprint} |",
        f"| **Severity** | {sev} |",
        f"| **Status** | {'Candidate: confirmed by a deterministic check' if f.deterministic else 'Candidate: AI judgement, needs human review'} |",
        f"| **Target** | {_md(target)} |",
        f"| **Page** | {_md(f.url)} |",
        f"| **Found by** | {f.oracle} check, charter {f.charter_id} |",
        f"| **Business rule broken** | {_md(f.business_rule or 'none named')} |",
        f"| **Expected** | {_md(f.expected or '—')} |",
        f"| **Actual** | {_md(f.actual or f.title)} |",
        *([f"| **Hypothesis** | {_md(idea.statement)} |"] if idea else []),
        *([f"| **Test pack** | {_md(f'{idea.test_id} {idea.test}: {idea.expected_result}')} |"] if idea and idea.test_id else []),
        "",
        "## Steps to reproduce",
        "",
    ]
    if f.steps:
        lines += ["| # | Step | Playwright | Expected | Actual |", "|---|---|---|---|---|"]
        for s in f.steps:
            ev = s.evaluation
            lines.append(
                f"| {s.index} | {_md(describe_step(s.to_json()))} | `{_md(s.code).replace('`', '')}` | {_md(s.action.expected or '—')} | {_md(ev.actual if ev else ('Done' if s.ok else s.error))} |"
            )
    else:
        lines.append(f"1. Open {_md(f.url)}: the problem shows on the page as it loads.")
    lines += ["", "## Details", "", "```text", f.detail[:3000], "```", "", "## Evidence", "", "Paths are relative to the run folder.", ""]
    lines += [f"- **{k}:** `{v}`" for k, v in session_files.items()]
    if f.state:
        lines += ["", "**Application state when found**", ""]
        lines += [f"- {k}: {_md(v)}" for k, v in f.state.data.items()]
        if f.state.cookies:
            lines.append(f"- cookies: {', '.join(f.state.cookies)}")
    if f.network:
        lines += ["", "**Network during the step**", "", "```text", *f.network, "```"]
    if f.console:
        lines += ["", "**Console during the step**", "", "```text", *f.console, "```"]
    lines.append("")
    return "\n".join(lines)


def write_candidate(f: Finding, target: str, session_dir: Path, out_dir: Path, session_files: dict[str, str]) -> str:
    path = session_dir / "defects" / f"{f.fingerprint}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(defect_candidate(f, target, session_files), encoding="utf-8")
    return path.relative_to(out_dir).as_posix()
