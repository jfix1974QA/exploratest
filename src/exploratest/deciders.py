"""
Deciders choose the agent's next action. The LLM decider asks an OpenAI model; the heuristic decider needs no API
key and is seeded, so offline and CI runs are reproducible. The LLM decider falls back to the heuristic one for any
step where the model's reply is unusable.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol
from urllib.parse import urlsplit

from pydantic import TypeAdapter, ValidationError

from .config import InputGroup, PlannedCharter
from .models import Action, Click, Done, Fill, Finding, Goto, Observation, PageElement, Step

M32 = 0xFFFFFFFF


@dataclass
class DecideInput:
    charter: PlannedCharter
    observation: Observation
    history: list[Step]
    inputs: list[InputGroup]
    steps_left: int
    findings: list[Finding] = field(default_factory=list)
    persona: str | None = None
    opportunity: str | None = None
    """The testing opportunity the analyse stage identified, for the decider to pursue."""
    focus: str | None = None
    """A field to investigate (by accessible name), when the analyse stage is following up unusual behaviour."""


class Decider(Protocol):
    name: str

    def decide(self, input: DecideInput) -> Action: ...


def rng(seed: int) -> Callable[[], float]:
    """Small seeded PRNG (mulberry32), so offline runs are reproducible."""
    a = seed & M32

    def next_random() -> float:
        nonlocal a
        a = (a + 0x6D2B79F5) & M32
        t = a
        t = ((t ^ (t >> 15)) * (t | 1)) & M32
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & M32)) & M32
        return ((t ^ (t >> 14)) & M32) / 4294967296

    return next_random


def hash_seed(*parts: str | int) -> int:
    """FNV-1a over the parts joined with "|"."""
    h = 2166136261
    for ch in "|".join(str(p) for p in parts):
        h = ((h ^ ord(ch)) * 16777619) & M32
    return h


def js_number(n: float) -> str:
    """A number as JavaScript's String(n) writes it for the values used here (5, not 5.0)."""
    return str(int(n)) if float(n).is_integer() else repr(float(n))


_STOP_WORDS = {
    "with",
    "and",
    "the",
    "while",
    "every",
    "each",
    "into",
    "from",
    "that",
    "this",
    "tour",
    "values",
    "invalid",
    "unusual",
    "discover",
}


def _singular(w: str) -> str:
    return re.sub(r"s$", "", re.sub(r"ies$", "y", w))


def charter_keywords(charter: PlannedCharter) -> list[str]:
    """Words from the charter's area and mission, used to favour forms that matter to it ("discount", "quantity"…)."""
    text = f"{charter.area} {charter.mission.explore} {charter.mission.with_}".lower()
    stems = [_singular(w) for w in re.findall(r"[a-z]{4,}", text) if w not in _STOP_WORDS]
    return list(dict.fromkeys(stems))


VALID_VALUE_RATE = 0.35
_NUMERIC = re.compile(r"^\s*-?(\d+(\.\d+)?|\.\d+)(e\d+)?\s*$", re.I)
_FILLABLE = {"textbox", "spinbutton"}


def boundary_values(el: PageElement) -> list[str]:
    """Classic boundary-value analysis from a number field's min/max: just outside, on, and zero."""
    if el.role != "spinbutton":
        return []
    out: dict[float, None] = {0: None}
    if el.min is not None and math.isfinite(el.min):
        out.update({el.min - 1: None, el.min: None})
    if el.max is not None and math.isfinite(el.max):
        out.update({el.max: None, el.max + 1: None})
    return [js_number(n) for n in out]


def _words(s: str) -> list[str]:
    return [_singular(w) for w in re.findall(r"[a-z]{3,}", s.lower())]


def groups_for_field(el: PageElement, groups: list[InputGroup]) -> list[InputGroup]:
    """Input groups that suit a field: by name ("discount_codes" ↔ "Discount code"), by type, numbers ↔ number fields."""
    field_words = set(_words(el.name)) | ({_singular(el.input_type)} if el.input_type else set())
    named = [g for g in groups if any(w in field_words for w in _words(g.set.removeprefix("test_data.")))]
    if named:
        return named
    if el.role == "spinbutton":
        return [g for g in groups if sum(1 for v in g.values if _NUMERIC.match(v)) >= len(g.values) / 2]
    return groups


def valid_value(el: PageElement, groups: list[InputGroup]) -> str:
    """A value the application should accept: profile test data first, otherwise a sensible default."""
    test_data = next((g for g in groups_for_field(el, groups) if g.set.startswith("test_data.")), None)
    if test_data:
        return test_data.values[0]
    if el.role == "spinbutton":
        return js_number(el.min) if el.min is not None and el.min > 1 else "1"
    if el.input_type == "email" or re.search(r"e-?mail", el.name, re.I):
        return "buyer@example.test"
    if re.search(r"name", el.name, re.I):
        return "Test Buyer"
    return el.value or "Test"


def _origin(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"


class HeuristicDecider:
    """
    Offline decider: no LLM, seeded randomness guided by the charter. Each form submission puts one exploratory
    input from the charter's input sets into one field and sensible values everywhere else, so the session still
    gets deep into flows.
    """

    name = "heuristic"

    def __init__(self, seed: int) -> None:
        self.random = rng(seed)
        self.queue: list[tuple[str, PageElement, Action]] = []
        """The rest of a plan: the page it is for, the element each action uses (as seen when planned), and the action."""
        self.visited_links: set[str] = set()
        self.submissions: dict[str, int] = {}

    @staticmethod
    def _plan(obs: Observation, actions: list[Action]) -> list[tuple[str, PageElement, Action]]:
        elements = {e.ref: e for e in obs.elements}
        return [(obs.url, elements[a.ref], a) for a in actions if isinstance(a, Click | Fill)]

    def _pick(self, items: list[Any]) -> Any:
        return items[math.floor(self.random() * len(items))]

    def _weighted_pick(self, items: list[Any], weight: Callable[[Any], float]) -> Any:
        total = sum(weight(i) for i in items)
        r = self.random() * total
        for i in items:
            r -= weight(i)
            if r <= 0:
                return i
        return items[-1]

    def decide(self, input: DecideInput) -> Action:
        obs, inputs, charter = input.observation, input.inputs, input.charter
        if input.steps_left <= 0:
            return Done(reason="step budget used")
        if obs.status == "blocked-captcha":
            return Done(reason="CAPTCHA shown: stopping as the profile requires")

        if self.queue:
            url, planned, action = self.queue.pop(0)
            now = next((e for e in obs.elements if e.ref == planned.ref), None)
            if url == obs.url and now is not None and (now.role, now.name) == (planned.role, planned.name):
                return action
            self.queue = []  # the page changed, or something opened over it: the plan is stale

        keywords = charter_keywords(charter)

        def relevance(text: str) -> int:
            low = text.lower()
            return sum(1 for k in keywords if k in low)

        forms: dict[int, list[PageElement]] = {}
        for el in obs.elements:
            if el.form >= 0:
                forms.setdefault(el.form, []).append(el)
        usable = [(i, els) for i, els in forms.items() if any(e.submits for e in els)]
        relevant = [(i, els) for i, els in usable if relevance(" ".join(e.name for e in els)) > 0]
        p_form = 0.7 if inputs else 0.25

        # Following up unusual behaviour: go back to the field behind it and try a value not yet tried there.
        lead = next(
            ((els, f) for _, els in usable for f in els if input.focus and f.role in _FILLABLE and f.name == input.focus),
            None,
        )
        if lead is not None:
            els, focus = lead
            tried = {s.action.value for s in input.history if isinstance(s.action, Fill) and s.code.startswith(focus.locator)}
            untried = [
                v for v in [*boundary_values(focus), *(v for g in groups_for_field(focus, inputs) for v in g.values)] if v not in tried
            ]
            value = untried[0] if untried else valid_value(focus, inputs)
            follow_up: list[Action] = [
                Fill(ref=f.ref, value=value, reason=f'follow up unusual behaviour: try "{value}" in "{f.name}"')
                if f.ref == focus.ref
                else Fill(ref=f.ref, value=valid_value(f, inputs), reason="valid value so the flow can continue")
                for f in els
                if f.role in _FILLABLE
            ]
            submit = next(e for e in els if e.submits)
            follow_up.append(Click(ref=submit.ref, reason=f'submit "{submit.name or "form"}" to see if the behaviour repeats'))
            self.queue = self._plan(obs, follow_up[1:])
            return follow_up[0]

        # On a page with nothing relevant to the charter, head back to where the charter's work is.
        if inputs and not relevant and self.random() < 0.25:
            return Goto(path=self._pick(charter.start_paths), reason="nothing relevant here; return to a charter start page")

        if usable and self.random() < p_form:
            # A form is identified by its fields, so a site-wide form (a footer newsletter) counts as one form everywhere.
            def signature(els: list[PageElement]) -> str:
                return "|".join(f"{e.role}:{e.name}" for e in els)

            def weight(item: tuple[int, list[PageElement]]) -> float:
                els = item[1]
                return (1 + 4 * relevance(" ".join(e.name for e in els))) / (1 + self.submissions.get(signature(els), 0))

            _, els = self._weighted_pick(usable, weight)
            self.submissions[signature(els)] = self.submissions.get(signature(els), 0) + 1
            fields = [e for e in els if e.role in _FILLABLE]
            target_ref = self._pick(fields).ref if fields else None
            money = "ledger" in charter.oracles  # one good transaction first, then each value in turn: its list is in order of risk
            entered = {(s.code.split(".fill(")[0], s.action.value) for s in input.history if isinstance(s.action, Fill)}
            valid = money and not any(
                isinstance(s.action, Click) and s.code.startswith(e.locator) for s in input.history for e in els if e.submits
            )
            actions: list[Action] = []
            for f in fields:
                # Mix valid and exploratory values, like a tester: the flow must get deep enough for state bugs to appear.
                if f.ref != target_ref or valid or (not money and self.random() < VALID_VALUE_RATE):
                    actions.append(Fill(ref=f.ref, value=valid_value(f, inputs), reason="valid value so the flow can continue"))
                    continue
                pool = [v for g in groups_for_field(f, inputs) for v in g.values]
                bounds = boundary_values(f)
                untried = [v for v in pool if (f.locator, v) not in entered]
                if money and untried:
                    value = untried[0]
                elif bounds and (not pool or self.random() < 0.5):
                    value = self._pick(bounds)
                elif pool:
                    value = self._pick(pool)
                else:
                    value = valid_value(f, inputs)
                actions.append(Fill(ref=f.ref, value=value, reason=f'{charter.technique}: try "{value}" in "{f.name or "unnamed field"}"'))
            # Two lists with the same choices (from and to accounts) start on the same one: money must go somewhere else.
            lists = [e for e in els if e.role == "combobox" and len(e.options or []) > 1]
            pair = next(((a, b) for a, b in zip(lists, lists[1:], strict=False) if a.options == b.options and a.value == b.value), None)
            if pair:
                other = next(o for o in reversed(pair[1].options or []) if o != pair[1].value)
                actions.append(Fill(ref=pair[1].ref, value=other, reason=f'choose a different "{pair[1].name}" from "{pair[0].name}"'))
            submit = self._pick([e for e in els if e.submits])
            double = "double click" in charter.technique and (valid or self.random() < 0.5)
            twice = " twice quickly: it must count once" if double else ""
            actions.append(Click(ref=submit.ref, double=double, reason=f'submit "{submit.name or "form"}"{twice}'))
            self.queue = self._plan(obs, actions[1:])
            return actions[0]

        origin = _origin(obs.url)
        links = [e for e in obs.elements if e.role == "link" and e.href and _origin(e.href) == origin]
        fresh = [lnk for lnk in links if lnk.href.split("#")[0] not in self.visited_links]  # type: ignore[union-attr]
        if self.random() < 0.1 or not links:
            return Goto(path=self._pick(charter.start_paths), reason="return to a charter start page")
        candidates = fresh or links
        link = self._weighted_pick(candidates, lambda lnk: 1 + 3 * relevance(f"{lnk.name} {urlsplit(lnk.href).path}"))
        self.visited_links.add(link.href.split("#")[0])
        return Click(ref=link.ref, reason=f'visit unexplored link "{link.name}"' if fresh else f'revisit "{link.name}"')


SYSTEM_PROMPT = """You are Exploratest, an expert exploratory software tester driving a real browser.
Follow the charter's mission and pursue the TESTING OPPORTUNITY you are given. Think like a skilled tester: boundary values, invalid input, unusual orders of actions,
state changes (add, change, empty, refill), going back, repeating actions. Prefer actions likely to reveal bugs over
re-visiting the same pages. Deterministic oracles watch for server errors, script errors, broken links, accessibility
problems and wrong cart maths after every step, so you do not need to judge those yourself.
Rules: only use element refs from the current page; never enter real personal data, passwords or real card numbers;
stay on the site (goto only accepts paths starting with "/"); stop with "done" if a CAPTCHA appears.
Also state the behaviour you EXPECT from the action, as a correct application would behave; it is checked afterwards.
Reply with ONE JSON object:
{"type":"click","ref":N,"reason":"...","expected":"..."} | {"type":"fill","ref":N,"value":"...","reason":"...","expected":"..."} |
{"type":"goto","path":"/...","reason":"...","expected":"..."} | {"type":"back","reason":"...","expected":"..."} |
{"type":"done","reason":"..."}"""


def _describe(e: PageElement) -> str:
    parts = [f'[{e.ref}] {e.role} "{e.name}"']
    if e.input_type:
        parts.append(f"type={e.input_type}")
    if e.value:
        parts.append(f'value="{e.value[:40]}"')
    if e.form >= 0:
        parts.append(f"form={e.form}")
    if e.options and len(e.options) > 1:
        parts.append(f"options={json.dumps(e.options, ensure_ascii=False)}")
    if e.submits:
        parts.append("submits")
    if e.href:
        parts.append(f"→ {urlsplit(e.href).path}")
    return " ".join(parts)


def _describe_step(s: Step) -> str:
    a = s.action
    detail = f" [{a.ref}]" if isinstance(a, Click | Fill) else ""
    detail += f' "{a.value}"' if isinstance(a, Fill) else ""
    detail += f" {a.path}" if isinstance(a, Goto) else ""
    result = "" if s.ok else f" FAILED: {s.error}"
    kind = "double-click" if isinstance(a, Click) and a.double else a.type
    return f"{s.index}. {kind}{detail} on {urlsplit(s.url_before).path} → {urlsplit(s.url_after).path}{result}"


def build_user_prompt(input: DecideInput) -> str:
    c, obs = input.charter, input.observation
    inputs = "\n".join(f"  {g.set}: {json.dumps(g.values[:15], ensure_ascii=False)}" for g in input.inputs) or "  (none)"
    found = "; ".join(f.title for f in input.findings) or "none"
    recent = "\n".join(_describe_step(s) for s in input.history[-12:]) or "(none yet)"
    elements = "\n".join(_describe(e) for e in obs.elements) or "(none)"
    persona = f" Persona: {input.persona}." if input.persona else ""
    return f"""CHARTER: Explore {c.mission.explore} with {c.mission.with_} to discover {c.mission.discover}.
Technique: {c.technique}.{persona}
Suggested test inputs by set:
{inputs}
Steps left: {input.steps_left}
Problems already found this session: {found}
TESTING OPPORTUNITY: {input.opportunity or "(none identified)"}

RECENT STEPS:
{recent}

CURRENT PAGE: {obs.url} — "{obs.title}"
Visible text: {obs.text[:800]}

INTERACTIVE ELEMENTS:
{elements}

Choose the next action."""


_ACTION = TypeAdapter(Action)


class LlmDecider:
    """Asks an OpenAI chat model for each action. Falls back to the given decider for a step when the reply is unusable."""

    name = "llm"

    def __init__(
        self, client: Any, model: str, fallback: Decider, on_fallback: Callable[[str], None] = lambda _: None, memory: str = ""
    ) -> None:
        self.system = SYSTEM_PROMPT + (f"\n\n{memory}" if memory else "")
        self.client = client
        self.model = model
        self.fallback = fallback
        self.on_fallback = on_fallback

    def decide(self, input: DecideInput) -> Action:
        if input.steps_left <= 0:
            return Done(reason="step budget used")
        if input.observation.status == "blocked-captcha":
            return Done(reason="CAPTCHA shown: stopping as the profile requires")
        try:
            res = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": self.system}, {"role": "user", "content": build_user_prompt(input)}],
                response_format={"type": "json_object"},
            )
            action = _ACTION.validate_python(json.loads(res.choices[0].message.content or ""))
            if isinstance(action, Goto) and (not action.path.startswith("/") or action.path.startswith("//")):
                raise ValueError(f"model chose an off-site path {action.path!r}")
            if isinstance(action, Click | Fill) and not any(e.ref == action.ref for e in input.observation.elements):
                raise ValueError(f"model chose unknown ref {action.ref}")
            return action
        except Exception as err:  # noqa: BLE001 - any failure (API, JSON, schema) means: use the fallback for this step
            reason = "; ".join(e["msg"] for e in err.errors()) if isinstance(err, ValidationError) else str(err)
            self.on_fallback(reason[:200])
            return self.fallback.decide(input)
