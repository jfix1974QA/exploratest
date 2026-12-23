"""
Financial invariants: rules about money that must hold whatever a customer does. INVARIANTS lists them, FI01 to FI10.

The check compares the bank's own records before and after every step: the balances and histories that its pages read,
through the same addresses (ParaBank's layout), for the signed-in customer only. It never sends money itself.
"""

from __future__ import annotations

import re
import time
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Frame, Request, Response

from .models import Detection, Severity
from .oracles import Oracle, OracleContext, _fmt, money


@dataclass(frozen=True)
class Invariant:
    id: str
    text: str
    severity: Severity = "sev-critical"


INVARIANTS = {
    "debits-equal-credits": Invariant("FI01", "The source debit equals the destination credit"),
    "failed-moves-nothing": Invariant("FI02", "A failed transaction changes no balance and no history"),
    "completed-in-history": Invariant("FI03", "A completed transaction appears in the history of every account it touched", "sev-high"),
    "balances-reconcile": Invariant(
        "FI04", "Each balance is its opening balance plus credits minus debits, after any number of transactions"
    ),
    "no-duplicates": Invariant("FI05", "Repeated submissions do not duplicate a payment"),
    "zero-moves-nothing": Invariant("FI06", "A zero-value transaction moves no money and is not recorded", "sev-medium"),
    "negative-is-rejected": Invariant("FI07", "A negative amount is rejected", "sev-critical"),
    "same-on-every-page": Invariant("FI08", "An account shows the same balance on every page", "sev-high"),
    "right-accounts": Invariant("FI09", "A transaction affects only the accounts it names"),
    "precision-kept": Invariant("FI10", "Amounts keep their precision: whole cents, rounded the same way everywhere", "sev-high"),
}
WITHIN_BALANCE = "within-balance"
"""A business rule, not an invariant: a bank may agree an overdraft."""
_SEVERITY: dict[str, Severity] = {rule: i.severity for rule, i in INVARIANTS.items()} | {WITHIN_BALANCE: "sev-high"}
_UNSETTLES = {"debits-equal-credits", "failed-moves-nothing", "completed-in-history", "right-accounts", "precision-kept"}
"""Broken rules that explain a balance which no longer adds up, so that it is not reported twice."""

_API = re.compile(r"^(https?://[^/]+/(?:[^?#]*/)?services_proxy/bank)/([^?#]+)")
_CUSTOMER = re.compile(r"^customers/(\d+)/accounts$")
_KINDS = {"transfer": "Transfer", "billpay": "Bill payment", "createAccount": "New account", "requestLoan": "Loan request"}
MAX_ACCOUNTS = 12
"""Accounts whose histories are read. A customer with more is checked on the first ones."""
SAME_CLICK_SECONDS = 0.6
"""Identical requests closer together than this, with no page opened in between, come from one submission."""


def exact(value: Any) -> Decimal | None:
    """An amount in cents, with any fraction of a cent kept; None when it is not a number."""
    try:
        amount = Decimal(str(value).strip()) * 100
    except InvalidOperation:
        return None
    return amount.quantize(Decimal("0.0001")) if amount.is_finite() and abs(amount) < Decimal(10) ** 18 else None  # not float noise


def cents(value: Any) -> int | None:
    """A JSON amount (100.1, "25") in cents; None when it is not a whole number of cents."""
    amount = exact(value)
    return int(amount) if amount is not None and amount == amount.to_integral_value() else None


@dataclass(frozen=True)
class Entry:
    """One line of an account's history."""

    id: str
    type: str
    """Debit or Credit."""
    amount: int

    @property
    def effect(self) -> int:
        return self.amount if self.type.lower() == "credit" else -self.amount


@dataclass
class Books:
    """The customer's accounts at one moment: balances in cents, and the history of each account."""

    balances: dict[str, int] = field(default_factory=dict)
    history: dict[str, list[Entry]] = field(default_factory=dict)
    fractions: set[str] = field(default_factory=set)
    """Balances and history lines that are not whole cents, in words."""

    def new_entries(self, earlier: Books, account: str) -> list[Entry]:
        known = {e.id for e in earlier.history.get(account, [])}
        return [e for e in self.history.get(account, []) if e.id not in known]


@dataclass
class Movement:
    """A request to move money, and how the bank answered: ok is None when no answer was seen."""

    kind: str
    source: str | None
    target: str | None
    typed: str
    """The amount as it was sent."""
    ok: bool | None = None
    at: float = 0.0
    page: int = 0
    """How many pages had been opened when it was sent."""

    @property
    def value(self) -> Decimal | None:
        """The amount sent, in cents; None when it is not written as a plain number."""
        return exact(self.typed) if re.fullmatch(r"[-+]?\d+(\.\d*)?", self.typed.strip()) else None

    @property
    def amount(self) -> int | None:
        """The amount, when it is above zero and a whole number of cents."""
        v = self.value
        return int(v) if v is not None and v > 0 and v == v.to_integral_value() else None

    def describe(self) -> str:
        name = _KINDS.get(self.kind, self.kind)
        money = f" of {_usd(self.amount)}" if self.amount is not None else f' of "{self.typed}"' if self.typed else ""
        return name + money


def _usd(amount: int) -> str:
    return f"{'-' if amount < 0 else ''}${_fmt(abs(amount))}"


def _change(amount: int) -> str:
    return "did not change" if amount == 0 else f"{'rose' if amount > 0 else 'fell'} by {_usd(abs(amount))}"


def duplicated(moves: Iterable[Movement]) -> list[tuple[Movement, int]]:
    """Movements the bank carried out more than once for one submission, with how many times."""
    out: list[tuple[Movement, int]] = []
    last: Movement | None = None
    for m in sorted((m for m in moves if m.ok), key=lambda m: m.at):
        same = last is not None and (m.kind, m.source, m.target, m.typed, m.page) == (
            last.kind,
            last.source,
            last.target,
            last.typed,
            last.page,
        )
        if same and last is not None and m.at - last.at <= SAME_CLICK_SECONDS:
            if out and out[-1][0] is last:
                out[-1] = (m, out[-1][1] + 1)
            else:
                out.append((m, 2))
        last = m
    return out


def _precision(before: Books, after: Books, delta: dict[str, int], done: list[Movement]) -> str | None:
    """Fractions of a cent that the bank keeps, or a typed fraction that it does not round the same way everywhere."""
    if new := sorted(after.fractions - before.fractions):
        return new[0]
    if len(done) != 1 or done[0].kind not in ("transfer", "billpay"):
        return None
    m = done[0]
    v = m.value
    if v is None or v <= 0 or v == v.to_integral_value() or m.source not in delta or m.source == m.target:
        return None
    near = {int(v.to_integral_value(rounding=ROUND_FLOOR)), int(v.to_integral_value(rounding=ROUND_CEILING))}
    moved = {m.source: -delta[m.source]} | ({m.target: delta[m.target]} if m.target in delta else {})
    if len(set(moved.values())) == 1 and set(moved.values()) <= near:
        return None
    return f"{m.describe()}: " + ", ".join(f"account {a} {_change(delta[a])}" for a in moved)


def _no_real_amount(after: Books, before: Books, delta: dict[str, int], moves: list[Movement]) -> list[tuple[str, str]]:
    """Completed transactions of zero or less."""
    out = []
    lines = sum(len(after.new_entries(before, a)) for a in delta)
    moved = " and ".join(f"account {a} {_change(d)}" for a, d in delta.items() if d)
    for m in moves:
        if m.value is None or m.value > 0:
            continue
        effect = moved or (f"{lines} line(s) were added to the history" if lines else "")
        if m.value < 0:
            out.append(("negative-is-rejected", f"{m.describe()} was accepted" + (f", and {effect}" if effect else "")))
        elif effect and len(moves) == 1:
            out.append(("zero-moves-nothing", f"{m.describe()} was carried out: {effect}"))
    return list(dict(out).items())


def broken_invariants(opening: Books, before: Books, after: Books, moves: list[Movement]) -> list[tuple[str, str]]:
    """
    The rules broken between two looks at the books, as (rule, what happened). opening is the first look of the
    session. Accounts that were not in both looks are not judged, and neither is what cannot be known, such as the
    effect of a request that was cut off, unless the books contradict themselves.
    """
    broken: dict[str, str] = {}
    both = [a for a in before.balances if a in after.balances]
    delta = {a: after.balances[a] - before.balances[a] for a in both}
    done = [m for m in moves if m.ok]
    certain = all(m.ok is not None for m in moves)

    if moves and all(m.ok is False for m in moves):
        moved = [f"account {a} {_change(d)}" for a, d in delta.items() if d]
        listed = [f"account {a} has {len(new)} new history line(s)" for a in both if (new := after.new_entries(before, a))]
        if moved or listed:
            broken["failed-moves-nothing"] = f"{moves[-1].describe()} failed, but {' and '.join(moved or listed)}"

    for m, times in duplicated(moves):
        broken["no-duplicates"] = f"{m.describe()} was submitted once, but carried out {times} times"
    broken |= dict(_no_real_amount(after, before, delta, done))
    if precision := _precision(before, after, delta, done):
        broken["precision-kept"] = precision

    plain = [m for m in done if m.kind in ("transfer", "billpay")]
    known = [m for m in plain if m.amount is not None and m.source in delta and (m.kind == "billpay" or m.target in delta)]
    for m in known:
        assert m.source and m.amount is not None
        had = before.balances[m.source] + sum(k.amount or 0 for k in known if k.target == m.source and k is not m)
        if m.amount > had:
            broken[WITHIN_BALANCE] = f"{m.describe()} was accepted from account {m.source}, which held {_usd(had)}"

    if plain and certain and len(known) == len(done):
        expected: Counter[str] = Counter()
        for m in known:
            assert m.source and m.amount is not None
            expected[m.source] -= m.amount
            if m.kind == "transfer" and m.target:
                expected[m.target] += m.amount
        wrong = [a for a in both if delta[a] != expected[a]]
        if wrong:
            named = {a for m in known for a in (m.source, m.target)}
            # every account moved by the same multiple: the money was moved again, which is a duplicate and not a mismatch
            ratios = {delta[a] / expected[a] if expected[a] else None for a in wrong}
            factor = next(iter(ratios)) if len(ratios) == 1 else None
            what = known[0].describe() if len(known) == 1 else f"{len(known)} transactions"
            facts = ", ".join(f"account {a} {_change(delta[a])} instead of {_usd(abs(expected[a]))}" for a in wrong)
            if any(delta[a] and a not in named for a in wrong):
                broken["right-accounts"] = f"{what} named {' and '.join(sorted(a for a in named if a))}, but {facts}"
            elif len(known) == 1 and factor is not None and factor >= 2 and factor == int(factor):
                broken.setdefault("no-duplicates", f"{what} was submitted once, but moved the money {int(factor)} times")
            else:
                rule = "debits-equal-credits" if any(m.kind == "transfer" for m in known) else "balances-reconcile"
                broken[rule] = f"{what}: {facts}"
    elif (
        moves
        and sum(delta.values())
        and all(m.kind == "transfer" and m.source in delta and m.target in delta for m in moves)
        and not broken.keys() & {"failed-moves-nothing", "precision-kept"}
    ):
        # the amount or the outcome is not known, but money moved between the customer's own accounts can only change places
        broken["debits-equal-credits"] = f"{moves[-1].describe()} changed the customer's total money by {_usd(sum(delta.values()))}"

    wanted: Counter[tuple[str, str, int]] = Counter()
    for m in known:
        assert m.source and m.amount is not None
        wanted[(m.source, "debit", m.amount)] += 1
        if m.kind == "transfer" and m.target:
            wanted[(m.target, "credit", m.amount)] += 1
    found = Counter((a, e.type.lower(), e.amount) for a in both if a in after.history for e in after.new_entries(before, a))
    missing = [
        f"a {side} of {_usd(amount)} in account {a}"
        for (a, side, amount), n in wanted.items()
        if a in after.history and found[(a, side, amount)] < n
    ]
    if missing and "right-accounts" not in broken:
        what = known[0].describe() if len(known) == 1 else "A transaction"
        broken["completed-in-history"] = f"{what} was completed, but its history is missing {' and '.join(missing)}"

    if not broken.keys() & _UNSETTLES and "balances-reconcile" not in broken:
        for a in both:
            if a not in opening.balances or a not in opening.history or a not in after.history:
                continue
            entries = after.new_entries(opening, a)
            should = opening.balances[a] + sum(e.effect for e in entries)
            if after.balances[a] != should:
                broken["balances-reconcile"] = (
                    f"Account {a} shows {_usd(after.balances[a])}, but its opening balance of {_usd(opening.balances[a])} "
                    f"and the {len(entries)} transaction(s) since make {_usd(should)}"
                )
                break
    return list(broken.items())


def shown_differently(shown: list[list[str]], books: Books) -> str | None:
    """The first balance on a page that is not the one in the bank's records."""
    for account, text in shown:
        amount = money(text)
        if amount is not None and account in books.balances and amount != books.balances[account]:
            return f"This page shows {_usd(amount)} for account {account}, but the bank's records hold {_usd(books.balances[account])}"
    return None


# Balances on the page: the accounts table, and the details of one account
_SHOWN_JS = """() => {
  const text = (el) => (el?.innerText ?? '').trim();
  const table = document.querySelector('#accountTable');
  const column = table ? Array.from(table.rows[0]?.cells ?? []).findIndex((c) => /balance/i.test(c.innerText)) : -1;
  const rows = column > 0 ? Array.from(table.rows).slice(1).map((r) => [text(r.cells[0]), text(r.cells[column])]) : [];
  const id = text(document.querySelector('#accountId')), balance = text(document.querySelector('#balance'));
  return id && balance ? [...rows, [id, balance]] : rows;
}"""


class LedgerOracle(Oracle):
    """Watches the money requests a page sends, and checks the bank's books after every step."""

    id = "ledger"

    def __init__(self) -> None:
        self.base = self.customer = ""
        self.moves: list[Movement] = []
        self.answers: list[tuple[Movement, Response]] = []
        self.by_request: dict[Any, Movement] = {}
        self.pages = 0
        self.opening: Books | None = None
        self.last: Books | None = None
        self.loans: set[str] = set()

    def attach(self, ctx: OracleContext) -> None:
        def on_request(req: Request) -> None:
            m = _API.match(req.url)
            if not m or not ctx.is_allowed_host(req.url):
                return
            if customer := _CUSTOMER.match(m[2]):
                self.base, self.customer = m[1], customer[1]
            elif req.method == "POST" and m[2] in _KINDS:
                q = {k: v[0] for k, v in parse_qs(urlsplit(req.url).query, keep_blank_values=True).items()}
                move = Movement(
                    kind=m[2],
                    source=q.get("fromAccountId") or q.get("accountId"),
                    target=q.get("toAccountId"),
                    typed=q.get("amount", ""),
                    at=time.monotonic(),
                    page=self.pages,
                )
                self.moves.append(move)
                self.by_request[req] = move

        def on_response(res: Response) -> None:
            if move := self.by_request.pop(res.request, None):
                move.ok = res.status < 400
                if move.kind == "requestLoan" and move.ok:
                    self.answers.append((move, res))

        def on_navigated(frame: Frame) -> None:
            if frame.parent_frame is None:
                self.pages += 1

        ctx.page.on("request", on_request)
        ctx.page.on("response", on_response)
        ctx.page.on("framenavigated", on_navigated)

    def check(self, ctx: OracleContext) -> list[Detection]:
        moves, self.moves = self.moves, []
        for move, res in self.answers:  # a refused loan is answered with 200
            try:
                move.ok = bool(res.json().get("approved"))
            except (PlaywrightError, ValueError, AttributeError):
                move.ok = None
        self.answers = []
        if not self.customer:
            return []
        now = self._read(ctx, bool(moves))
        if now is None:
            return []  # the books could not be read: nothing is judged, and the next look is compared with the last good one
        before, self.last = self.last, now
        if before is None or self.opening is None:
            self.opening = now
            return []
        for account, balance in now.balances.items():
            if account not in self.opening.balances:  # opened during the session: judged from the first time it is seen
                self.opening.balances[account] = balance
                self.opening.history[account] = list(now.history.get(account, []))
        broken = broken_invariants(self.opening, before, now, [m for m in moves if not {m.source, m.target} & self.loans])
        if different := shown_differently(self._shown(ctx), now):
            broken.append(("same-on-every-page", different))
        if broken:
            self.opening = Books(dict(now.balances), {a: list(h) for a, h in now.history.items()})  # report each problem once
        books = "\n".join(
            f"Account {a}: {_usd(before.balances[a]) if a in before.balances else 'new'} → {_usd(b)}" for a, b in now.balances.items()
        )
        sent = "\n".join(f"{m.describe()} from {m.source} to {m.target or 'a payee'}: {_OUTCOME[m.ok]}" for m in moves) or "none"
        return [
            Detection(
                oracle=self.id,
                rule=rule,
                severity=_SEVERITY[rule],
                title=f"{INVARIANTS[rule].id if rule in INVARIANTS else 'Overdrawn'}: {message}",
                detail=f"{message}\n\n{f'{INVARIANTS[rule].id}: {INVARIANTS[rule].text}.' if rule in INVARIANTS else 'A transaction needs enough money in the account.'}"
                f"\n\nBalances before and after the step:\n{books}\n\nMoney requests sent by the page:\n{sent}",
                url=ctx.page.url,
            )
            for rule, message in broken
        ]

    def summary(self) -> dict[str, str]:
        """The balances and the latest transactions, for the AI and the evidence."""
        if self.last is None or self.opening is None:
            return {}
        recent = [
            f"{e.type} {_usd(e.amount)} in {a}"
            for a in self.last.balances
            if a in self.opening.history
            for e in self.last.new_entries(self.opening, a)
        ]
        return {
            "accounts": "; ".join(f"{a} {_usd(b)}" for a, b in self.last.balances.items()),
            "transactions since the start": "; ".join(recent[-8:]) or "none",
        }

    def _read(self, ctx: OracleContext, moved: bool) -> Books | None:
        """The books now. A history is read again only when it may have changed: the site is shared, so requests are few."""
        try:
            rows = self._get(ctx, f"customers/{self.customer}/accounts")
            self.loans = {str(r["id"]) for r in rows if r.get("type") == "LOAN"}
            books = Books()
            for r in rows:
                if str(r["id"]) not in self.loans:
                    books.balances[str(r["id"])] = self._whole(books, r["balance"], f"The balance of account {r['id']}")
            if self.last and not moved and books.balances == self.last.balances:
                books.history, books.fractions = self.last.history, self.last.fractions | books.fractions
                return books
            for account in list(books.balances)[:MAX_ACCOUNTS]:
                lines = self._get(ctx, f"accounts/{account}/transactions")
                books.history[account] = [
                    Entry(str(t["id"]), str(t["type"]), self._whole(books, t["amount"], f"{t['type']} {t['id']} in account {account}"))
                    for t in lines
                ]
            return books
        except (PlaywrightError, ValueError, KeyError, TypeError, AttributeError):
            return None

    @staticmethod
    def _whole(books: Books, value: Any, what: str) -> int:
        """The amount in whole cents, noting any fraction of a cent."""
        amount = exact(value)
        if amount is None:
            raise ValueError(f"{what} is not an amount")
        if amount != amount.to_integral_value():
            books.fractions.add(f"{what} is {value}, which is not a whole number of cents")
        return int(amount.to_integral_value(rounding=ROUND_HALF_UP))

    @staticmethod
    def _shown(ctx: OracleContext) -> list[list[str]]:
        try:
            return ctx.page.evaluate(_SHOWN_JS) if ctx.is_allowed_host(ctx.page.url) else []
        except PlaywrightError:
            return []

    def _get(self, ctx: OracleContext, path: str) -> list[dict[str, Any]]:
        res = ctx.page.request.get(f"{self.base}/{path}", headers={"accept": "application/json"}, timeout=10_000)
        if not res.ok:
            raise ValueError(f"HTTP {res.status}")
        rows = res.json()
        if not isinstance(rows, list):
            raise ValueError("not a list")
        return rows


_OUTCOME = {True: "completed", False: "refused", None: "no answer seen"}
