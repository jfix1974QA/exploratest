"""
Oracles: deterministic checks that decide what counts as a bug. Each watches the page while the agent explores
(attach) and reports new problems after every step (check).
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from urllib.parse import urljoin, urlsplit

from playwright.sync_api import ConsoleMessage, Page, Response
from playwright.sync_api import Error as PlaywrightError

from .models import Detection, Severity


@dataclass
class OracleContext:
    page: Page
    is_allowed_host: Callable[[str], bool]


class Oracle:
    id: str = ""

    def attach(self, ctx: OracleContext) -> None:
        """Subscribe to page events. Called once per session, before exploring."""

    def check(self, ctx: OracleContext) -> list[Detection]:
        """Detections since the last call. Called after every action."""
        return []


class BufferedOracle(Oracle):
    """Collects events between checks and hands them over once."""

    def __init__(self) -> None:
        self.buffer: list[Detection] = []

    def check(self, ctx: OracleContext) -> list[Detection]:
        out, self.buffer = self.buffer, []
        return out


def rule_of(message: str) -> str:
    """Short, stable rule key from an error message: digits and quoted values removed."""
    first = message.split("\n")[0]
    return re.sub(r"\d+", "n", re.sub(r"([\"'`]).*?\1", '""', first))[:120]


# Scripts Shopify runs on every store (analytics, wallets, its login pages): the store's owner cannot change them.
_PLATFORM_URL = re.compile(r"^https?://(?:(?:[\w-]+\.)*(?:shopifycdn\.com|shopify\.com)/|[^/]+/cdn/(?:shopifycloud|wpm)/)", re.I)
_URL = re.compile(r"https?://[^\s'\"()]+")


def is_platform_noise(oracle: str, detail: str) -> bool:
    """
    A console error that names only the hosting platform's own scripts. It is not a defect of the target, and is often
    caused by this tool: the host guard blocks the analytics those scripts send to other hosts.
    """
    urls = _URL.findall(detail)
    return oracle == "console-errors" and bool(urls) and all(_PLATFORM_URL.match(u) for u in urls)


def _path(url: str) -> str:
    return urlsplit(url).path


class ConsoleErrorsOracle(BufferedOracle):
    id = "console-errors"

    def attach(self, ctx: OracleContext) -> None:
        def on_console(msg: ConsoleMessage) -> None:
            if msg.type != "error":
                return
            text = msg.text
            # Failed resource loads are reported by the http-5xx and broken-links oracles instead.
            if text.startswith("Failed to load resource"):
                return
            self.buffer.append(
                Detection(
                    oracle=self.id,
                    rule=rule_of(text),
                    severity="sev-low",
                    title=f"Console error: {text[:80]}",
                    detail=text,
                    url=ctx.page.url,
                )
            )

        ctx.page.on("console", on_console)


class PageErrorsOracle(BufferedOracle):
    id = "page-errors"

    def attach(self, ctx: OracleContext) -> None:
        def on_error(err: PlaywrightError) -> None:
            name = err.name or "Error"
            self.buffer.append(
                Detection(
                    oracle=self.id,
                    rule=rule_of(f"{name}: {err.message}"),
                    severity="sev-medium",
                    title=f"Uncaught {name}: {err.message[:80]}",
                    detail=err.stack or err.message,
                    url=ctx.page.url,
                )
            )

        ctx.page.on("pageerror", on_error)


class Http5xxOracle(BufferedOracle):
    id = "http-5xx"

    def attach(self, ctx: OracleContext) -> None:
        def on_response(res: Response) -> None:
            if res.status < 500 or not ctx.is_allowed_host(res.url):
                return
            req = res.request
            body = req.post_data
            self.buffer.append(
                Detection(
                    oracle=self.id,
                    rule=f"{req.method} {res.status}",
                    severity="sev-high",
                    title=f"Server error {res.status} on {req.method} {_path(res.url)}",
                    detail=f"{req.method} {res.url} → {res.status} {res.status_text}" + (f"\nRequest body: {body[:500]}" if body else ""),
                    url=res.url,
                )
            )

        ctx.page.on("response", on_response)


class BrokenLinksOracle(BufferedOracle):
    id = "broken-links"

    def attach(self, ctx: OracleContext) -> None:
        def on_response(res: Response) -> None:
            req = res.request
            if res.status not in (404, 410) or not req.is_navigation_request() or not ctx.is_allowed_host(res.url):
                return
            referrer = req.headers.get("referer", "unknown page")
            self.buffer.append(
                Detection(
                    oracle=self.id,
                    rule=str(res.status),
                    severity="sev-medium",
                    title=f"Broken link: {_path(res.url)} returns {res.status}",
                    detail=f"Navigation to {res.url} returned {res.status}. Linked from {referrer}.",
                    url=res.url,
                )
            )

        ctx.page.on("response", on_response)


AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]
_IMPACT: dict[str, Severity] = {"critical": "sev-high", "serious": "sev-medium"}


@cache
def axe_source() -> str:
    """axe-core, as shipped with axe-playwright-python."""
    return files("axe_playwright_python").joinpath("axe.min.js").read_text(encoding="utf-8")


def run_axe(page: Page) -> list[dict]:
    """WCAG 2.2 AA scan of the current page with axe-core. Returns axe's violations."""
    if not page.evaluate("() => typeof window.axe === 'object'"):
        page.evaluate(axe_source())
    result = page.evaluate("tags => window.axe.run(document, { runOnly: { type: 'tag', values: tags } })", AXE_TAGS)
    return list(result["violations"])


_XT_REF = re.compile(r'\s+data-xt-ref="[^"]*"')


class AccessibilityOracle(Oracle):
    """WCAG 2.2 AA scan with axe, once per distinct page path. Only serious and critical issues are reported."""

    id = "accessibility"

    def __init__(self) -> None:
        self.scanned: set[str] = set()

    def check(self, ctx: OracleContext) -> list[Detection]:
        url = ctx.page.url
        if not ctx.is_allowed_host(url):
            return []
        key = _path(url)
        if key in self.scanned:
            return []
        self.scanned.add(key)
        out = []
        for v in run_axe(ctx.page):
            severity = _IMPACT.get(v.get("impact") or "")
            if not severity:
                continue
            nodes = v.get("nodes", [])
            elements = "\n".join(
                f"  {' '.join(map(str, n['target']))}: {(n.get('failureSummary') or '').replace(chr(10), ' ')}" for n in nodes[:5]
            )
            wcag = ", ".join(t for t in v["tags"] if t.startswith("wcag"))
            out.append(
                Detection(
                    oracle=self.id,
                    rule=v["id"],
                    severity=severity,
                    title=f"Accessibility ({v['impact']}): {v['help']}",
                    detail=f"{v['description']}\nWCAG: {wcag}\nHelp: {v['helpUrl']}\nElements:\n{elements}",
                    url=url,
                    # The same element on every page (header, footer) is one problem, not one per page.
                    # axe's CSS selectors vary between pages, so key on the elements' own HTML instead.
                    # The agent's own element tags (data-xt-ref) are left out: they depend on when the page was observed.
                    location_key=",".join(sorted(re.sub(r"\s+", " ", _XT_REF.sub("", n["html"])).strip() for n in nodes)),
                )
            )
        return out


def _fmt(pence: int) -> str:
    return f"{pence / 100:.2f}"


def cart_invariants(cart: dict) -> list[tuple[str, str]]:
    """Cart arithmetic invariants on Shopify's Ajax Cart API shape (/cart.js). Returns (rule, message) for each one broken."""
    broken = []
    lines_sum = sum(i["final_line_price"] for i in cart["items"])
    if cart["items_subtotal_price"] != lines_sum:
        broken.append(("subtotal-equals-lines", f"Subtotal {_fmt(cart['items_subtotal_price'])} ≠ sum of line totals {_fmt(lines_sum)}"))
    discounts = sum(d["total_allocated_amount"] for d in cart.get("cart_level_discount_applications") or [])
    if cart["total_price"] != cart["items_subtotal_price"] - discounts:
        broken.append(
            (
                "total-equals-subtotal-minus-discounts",
                f"Total {_fmt(cart['total_price'])} ≠ subtotal {_fmt(cart['items_subtotal_price'])} − discounts {_fmt(discounts)}",
            )
        )
    if cart["total_price"] < 0:
        broken.append(("total-not-negative", f"Total is negative: {_fmt(cart['total_price'])}"))
    if cart["item_count"] == 0 and cart["total_price"] != 0:
        broken.append(("empty-cart-total-zero", f"Cart is empty but total is {_fmt(cart['total_price'])}"))
    return broken


class CartMathOracle(Oracle):
    """Cart arithmetic invariants, read from /cart.js. Each broken invariant is reported once per session."""

    id = "cart-math"

    def __init__(self) -> None:
        self.reported: set[str] = set()
        self.unavailable = False

    def check(self, ctx: OracleContext) -> list[Detection]:
        page = ctx.page
        if self.unavailable or not ctx.is_allowed_host(page.url):
            return []
        try:
            res = page.request.get(urljoin(page.url, "/cart.js"), headers={"accept": "application/json"})
            if not res.ok:
                raise ValueError(f"status {res.status}")
            cart = res.json()
            if not isinstance(cart.get("items"), list) or not isinstance(cart.get("total_price"), int):
                raise ValueError("unexpected shape")
        except (PlaywrightError, ValueError, AttributeError):
            self.unavailable = True  # target has no cart API: stay silent rather than report noise
            return []
        out = []
        for rule, message in cart_invariants(cart):
            if rule in self.reported:
                continue
            self.reported.add(rule)
            out.append(
                Detection(
                    oracle=self.id,
                    rule=rule,
                    severity="sev-high",
                    title=f"Cart maths: {message}",
                    detail=f"{message}\nCart state (/cart.js): {json.dumps(cart)}",
                    url=page.url,
                )
            )
        return out


_BANK_JS = """() => {
  const table = document.querySelector('#accountTable');
  const cell = (row, i) => (row.cells[i]?.innerText ?? '').trim();
  const balance = table ? Array.from(table.rows[0]?.cells ?? []).findIndex((c) => /balance/i.test(c.innerText)) : -1;
  return {
    rows: balance > 0 ? Array.from(table.rows).slice(1).filter((r) => cell(r, balance)).map((r) => [cell(r, 0), cell(r, balance)]) : [],
    text: document.body ? document.body.innerText : '',
  };
}"""
_AMOUNT = r"-?\s?\$?\s?-?[\d,]+(?:\.\d+)?"
_MOVED = re.compile(rf"({_AMOUNT}) has been transferred from|Bill Payment to .{{0,300}}? in the amount of ({_AMOUNT}) from", re.S)


def money(text: str) -> int | None:
    """An amount such as "$1,250.50", "-$20.00" or "$-20.00" in cents; None when it is not an amount."""
    t = re.sub(r"[\s,]", "", text)
    m = re.fullmatch(r"(-?)\$?(-?)(\d+)(?:\.(\d{1,2}))?", t)
    if not m or (m[1] and m[2]):
        return None
    cents = int(m[3]) * 100 + int((m[4] or "0").ljust(2, "0"))
    return -cents if m[1] or m[2] else cents


def bank_invariants(rows: list[list[str]], text: str) -> list[tuple[str, str]]:
    """Money rules on a bank's pages: the accounts table (name, balance) and the page's text. (rule, message) for each one broken."""
    broken = []
    amounts = [(name, balance, money(balance)) for name, balance in rows]
    bad = next(((name, balance) for name, balance, cents in amounts if cents is None), None)
    total = next((cents for name, _, cents in amounts if name.lower() == "total"), None)
    if bad:
        broken.append(("balance-is-an-amount", f"The balance of {bad[0] or 'an account'} is shown as {bad[1]!r}"))
    elif total is not None:
        accounts = sum(cents or 0 for name, _, cents in amounts if name.lower() != "total")
        if accounts != total:
            broken.append(("total-equals-accounts", f"Total {_fmt(total)} ≠ sum of the accounts {_fmt(accounts)}"))
    for m in _MOVED.finditer(text):
        shown = (m[1] or m[2]).strip()
        cents = money(shown)
        if cents is not None and cents <= 0:
            what = "Transfer" if m[1] else "Bill payment"
            broken.append(("only-positive-amounts-move", f"{what} of {shown} was accepted"))
    return broken


class BankMathOracle(Oracle):
    """Money rules read from a bank's pages (ParaBank's layout). Each broken rule is reported once per session."""

    id = "bank-math"

    def __init__(self) -> None:
        self.reported: set[str] = set()

    def check(self, ctx: OracleContext) -> list[Detection]:
        page = ctx.page
        if not ctx.is_allowed_host(page.url):
            return []
        try:
            try:
                page.wait_for_load_state("networkidle", timeout=3_000)  # balances and results are filled in by script
            except PlaywrightError:
                pass
            seen = page.evaluate(_BANK_JS)
        except PlaywrightError:
            return []
        out = []
        for rule, message in bank_invariants(seen["rows"], seen["text"]):
            if rule in self.reported:
                continue
            self.reported.add(rule)
            detail = f"{message}\nAccounts shown: {json.dumps(seen['rows'])}"
            out.append(
                Detection(oracle=self.id, rule=rule, severity="sev-high", title=f"Bank maths: {message}", detail=detail, url=page.url)
            )
        return out


def _ledger() -> Oracle:
    from .ledger import LedgerOracle  # it builds on this module

    return LedgerOracle()


FACTORIES: dict[str, Callable[[], Oracle]] = {
    "console-errors": ConsoleErrorsOracle,
    "page-errors": PageErrorsOracle,
    "http-5xx": Http5xxOracle,
    "broken-links": BrokenLinksOracle,
    "accessibility": AccessibilityOracle,
    "cart-math": CartMathOracle,
    "bank-math": BankMathOracle,
    "ledger": _ledger,
}
ORACLE_IDS = list(FACTORIES)


def create_oracles(ids: list[str]) -> list[Oracle]:
    out = []
    for oracle_id in ids:
        make = FACTORIES.get(oracle_id)
        if make is None:
            raise ValueError(f'Unknown oracle "{oracle_id}". Known: {", ".join(ORACLE_IDS)}')
        out.append(make())
    return out
