"""
The AI stages around each action in the exploratory testing loop:

- analyse: look at the application and identify the next testing opportunity;
- expect: state what should happen when the chosen action is done;
- evaluate: compare the actual behaviour with the expected behaviour.

Each has an OpenAI version and a rules version. The rules versions need no API key and are deterministic, so offline
and CI runs are reproducible; the OpenAI versions fall back to them for any reply that is unusable.

Only the OpenAI evaluator can report a bug of its own (oracle "ai-judge"). Such findings are AI judgements, so they are
marked as not deterministic: they need human review and never become regression tests automatically.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, ValidationError

from .config import BusinessRule, PlannedCharter
from .investigation import Lead
from .models import Action, Back, Click, Detection, Done, Evaluation, Fill, Finding, Goto, Observation, Severity, Step
from .oracles import rule_of

_FILLABLE = ("textbox", "spinbutton", "combobox")


def _path(url: str) -> str:
    try:
        return urlsplit(url).path or "/"
    except ValueError:
        return url


# ── analyse ───────────────────────────────────────────────────────────────────────────────────────────────────────


@dataclass
class AnalyseInput:
    charter: PlannedCharter
    observation: Observation
    history: list[Step]
    steps_left: int
    findings: list[Finding] = field(default_factory=list)
    persona: str | None = None
    risks: list[str] = field(default_factory=list)
    """Risky areas on the current page."""
    unusual: list[str] = field(default_factory=list)
    """Unusual behaviour seen in the last step."""
    lead: Lead | None = None
    """Unusual behaviour to investigate next, when there is one on this page."""


class Analyser(Protocol):
    name: str

    def analyse(self, input: AnalyseInput) -> str: ...


class RuleAnalyser:
    """Picks the next opportunity from what the page offers and what the session has not tried yet."""

    name = "rules"

    def analyse(self, input: AnalyseInput) -> str:
        obs, c = input.observation, input.charter
        here = _path(obs.url)
        if obs.status == "blocked-captcha":
            return "A CAPTCHA is shown: stop, as testing must never bypass bot protection."
        if input.lead is not None:
            how = (
                f'vary "{input.lead.field}" with neighbouring and repeated values'
                if input.lead.field
                else "repeat the action and see if it happens again"
            )
            return f"Investigate unusual behaviour on {here} ({input.lead.reason}): {how}."
        filled_here = {s.action.ref for s in input.history if isinstance(s.action, Fill) and _path(s.url_before) == here}
        fields = [e for e in obs.elements if e.role in _FILLABLE and e.ref not in filled_here]
        if fields:
            names = ", ".join(f'"{e.name or "unnamed field"}"' for e in fields[:3])
            return f"Untested input on {here} ({names}): use {c.technique} with boundary, invalid and unusual values."
        visited = {_path(s.url_after) for s in input.history} | {here}
        fresh = [e for e in obs.elements if e.role == "link" and e.href and _path(e.href) not in visited]
        if fresh:
            names = ", ".join(f'"{e.name}"' for e in fresh[:3])
            return f"{len(fresh)} page(s) not yet visited from {here}, such as {names}: widen coverage of {c.mission.explore}."
        return f"Everything on {here} has been tried: change state (go back, repeat, change amounts) to discover {c.mission.discover}."


ANALYSE_PROMPT = """You are Exploratest, an expert exploratory software tester analysing a web application in a real browser.
From the charter, the current page and what has been tried so far, identify the single most valuable NEXT testing
opportunity: an untested feature, input, state change or risky area where a bug is most likely, which serves the charter.
Reply with ONE JSON object: {"opportunity": "<one sentence: what to test next, where, and why it is risky>"}"""


class _Opportunity(BaseModel):
    opportunity: str = Field(min_length=3, max_length=400)


class LlmAnalyser:
    name = "llm"

    def __init__(
        self, client: Any, model: str, fallback: Analyser, on_fallback: Callable[[str], None] = lambda _: None, memory: str = ""
    ) -> None:
        self.client, self.model, self.fallback, self.on_fallback = client, model, fallback, on_fallback
        self.system = ANALYSE_PROMPT + (f"\n\n{memory}" if memory else "")

    def analyse(self, input: AnalyseInput) -> str:
        if input.observation.status == "blocked-captcha":
            return self.fallback.analyse(input)
        from .deciders import DecideInput, build_user_prompt

        prompt = build_user_prompt(
            DecideInput(
                charter=input.charter,
                observation=input.observation,
                history=input.history,
                inputs=[],
                steps_left=input.steps_left,
                findings=input.findings,
                persona=input.persona,
            )
        ).replace("Choose the next action.", investigation_notes(input) + "Identify the next testing opportunity.")
        try:
            reply = ask_openai(self.client, self.model, self.system, prompt)
            return _Opportunity.model_validate(reply).opportunity
        except Exception as err:  # noqa: BLE001 - any failure (API, JSON, schema) means: use the rules for this step
            self.on_fallback(_why(err))
            return self.fallback.analyse(input)


def investigation_notes(input: AnalyseInput) -> str:
    """Risks, unusual behaviour, the lead and the application state, for the AI analyser."""
    notes = []
    if input.observation.state and input.observation.state.data:
        notes.append("APPLICATION STATE: " + "; ".join(f"{k}: {v}" for k, v in input.observation.state.data.items()))
    if input.risks:
        notes.append("RISKS ON THIS PAGE: " + "; ".join(input.risks))
    if input.unusual:
        notes.append("UNUSUAL BEHAVIOUR IN THE LAST STEP: " + "; ".join(input.unusual))
    if input.lead:
        notes.append(f"LEAD TO INVESTIGATE: {input.lead.reason}" + (f' (vary "{input.lead.field}")' if input.lead.field else ""))
    return "\n".join(notes) + ("\n\n" if notes else "")


# ── expected behaviour ────────────────────────────────────────────────────────────────────────────────────────────


def expected_for(action: Action, observation: Observation) -> str:
    """What a tester expects from an action, when the decider did not say."""
    el = next((e for e in observation.elements if isinstance(action, Click | Fill) and e.ref == action.ref), None)
    if isinstance(action, Click) and el is not None and el.role == "link" and el.href:
        return f"Opens {_path(el.href)} without errors."
    if isinstance(action, Click) and action.double and el is not None and el.submits:
        return "The form is submitted once, however many times it is clicked."
    if isinstance(action, Click) and el is not None and el.submits:
        return "The form is submitted: the page shows the result, or a clear message if the input is not valid, with no errors."
    if isinstance(action, Click):
        return f'"{el.name if el else "The control"}" responds and the page stays usable, with no errors.'
    if isinstance(action, Fill) and el is not None and el.role == "combobox":
        return f'"{action.value}" is selected.'
    if isinstance(action, Fill):
        return f'The field accepts "{action.value}", or rejects it with a clear message.'
    if isinstance(action, Goto):
        return f"{_path(action.path)} loads without errors."
    if isinstance(action, Back):
        return "The previous page is shown again, in a consistent state."
    return "The session ends."


# ── evaluate ──────────────────────────────────────────────────────────────────────────────────────────────────────


@dataclass
class EvaluateInput:
    charter: PlannedCharter
    step: Step
    before: Observation
    after: Observation
    detections: list[Detection]
    """Problems the deterministic checks found after this step."""
    signals: list[str] = field(default_factory=list)
    """Unusual behaviour the browser reported during the step (failed or slow requests, console warnings)."""
    changes: list[str] = field(default_factory=list)
    """How the application state changed during the step."""
    business_rules: list[BusinessRule] = field(default_factory=list)


class Evaluator(Protocol):
    name: str

    def evaluate(self, input: EvaluateInput) -> tuple[Evaluation, Detection | None]: ...


class RuleEvaluator:
    """Compares actual with expected using facts the browser reports: checks, destination, field values."""

    name = "rules"

    def evaluate(self, input: EvaluateInput) -> tuple[Evaluation, Detection | None]:
        return _rules(input), None


def _rules(input: EvaluateInput) -> Evaluation:
    step, after, a = input.step, input.after, input.step.action
    now_on = f'now on {_path(after.url)} ("{after.title}")'

    def ev(verdict: Literal["as-expected", "unexpected", "unclear"], actual: str, reason: str) -> Evaluation:
        return Evaluation(verdict=verdict, actual=actual, reason=reason, by="rules")

    if input.detections:
        titles = "; ".join(d.title for d in input.detections)
        broken = list(dict.fromkeys(d.business_rule for d in input.detections if d.business_rule))
        why = f"Breaks the business rule: {'; '.join(broken)}" if broken else "The deterministic checks reported a problem after this step."
        return ev("unexpected", titles, why)
    if not step.ok:
        return ev("unclear", f"The action could not be done: {step.error}", "Nothing was learnt about the application.")
    if input.signals:
        return ev("unclear", "; ".join(input.signals), "Unusual behaviour that no check counts as a bug: worth investigating.")
    if isinstance(a, Click):
        el = next((e for e in input.before.elements if e.ref == a.ref), None)
        if el is not None and el.role == "link" and el.href:
            if _path(after.url) == _path(el.href):
                return ev("as-expected", f"Opened {_path(after.url)}.", "The link led where it said, with no errors.")
            return ev("unclear", f"Expected {_path(el.href)}, {now_on}.", "The link led elsewhere, possibly a redirect.")
    if isinstance(a, Goto) and _path(after.url) != _path(a.path):
        return ev("unclear", f"Expected {_path(a.path)}, {now_on}.", "The page redirected.")
    if isinstance(a, Fill):
        el = next((e for e in after.elements if e.ref == a.ref), None)
        if el is not None and el.role != "combobox" and el.value is not None and el.value != a.value:
            return ev("unclear", f'The field holds "{el.value}" instead of "{a.value}".', "The browser or the page changed the value.")
    return ev("as-expected", f"No errors; {now_on}.", "The application responded with no problems detected.")


EVALUATE_PROMPT = """You are Exploratest, an expert exploratory software tester. Judge ONE step of a test session:
compare the ACTUAL behaviour (the page before and after the action) with the EXPECTED behaviour.
Report a bug only for behaviour a user or the business would clearly consider wrong (wrong data, wrong page, lost
input, misleading or missing message, broken flow). Cosmetic preferences are not bugs. Problems already reported by
the deterministic checks are known: do not repeat them. If you cannot tell, say "unclear".
Reply with ONE JSON object:
Judge against the BUSINESS RULES too: breaking one is a bug, and the bug names its rule id.
{"verdict": "as-expected" | "unexpected" | "unclear", "actual": "<what happened>", "reason": "<why this verdict>",
 "bug": null | {"title": "<short bug title>", "severity": "sev-critical" | "sev-high" | "sev-medium" | "sev-low",
                "detail": "<expected vs actual, for a bug report>", "business_rule": null | "<rule id>"}}"""


class _Bug(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    severity: Severity
    detail: str = Field(max_length=2000)
    business_rule: str | None = None


class _Judgement(BaseModel):
    verdict: Literal["as-expected", "unexpected", "unclear"]
    actual: str = Field(max_length=600)
    reason: str = Field(max_length=600)
    bug: _Bug | None = None


def _page(o: Observation, chars: int = 700) -> str:
    return f'{o.url} — "{o.title}"\nVisible text: {o.text[:chars]}'


def build_evaluate_prompt(input: EvaluateInput) -> str:
    c, s = input.charter, input.step
    checks = "; ".join(d.title for d in input.detections) or "none"
    rules = "\n".join(f"- {r.id}: {r.rule}" for r in input.business_rules) or "- (none given)"
    return f"""CHARTER: Explore {c.mission.explore} with {c.mission.with_} to discover {c.mission.discover}.
TESTING OPPORTUNITY: {s.opportunity or "(none)"}
ACTION: {s.code}{"" if s.ok else f"  (FAILED: {s.error})"}
EXPECTED: {s.action.expected or "(not stated)"}

BEFORE: {_page(input.before)}

AFTER: {_page(input.after)}

Problems reported by the deterministic checks after this step: {checks}
Unusual behaviour reported by the browser: {"; ".join(input.signals) or "none"}
Application state changes: {"; ".join(input.changes) or "none"}

BUSINESS RULES:
{rules}

Evaluate the step."""


class LlmEvaluator:
    name = "llm"

    def __init__(self, client: Any, model: str, fallback: Evaluator, on_fallback: Callable[[str], None] = lambda _: None) -> None:
        self.client, self.model, self.fallback, self.on_fallback = client, model, fallback, on_fallback

    def evaluate(self, input: EvaluateInput) -> tuple[Evaluation, Detection | None]:
        if isinstance(input.step.action, Done):
            return self.fallback.evaluate(input)
        try:
            j = _Judgement.model_validate(ask_openai(self.client, self.model, EVALUATE_PROMPT, build_evaluate_prompt(input)))
        except Exception as err:  # noqa: BLE001 - any failure (API, JSON, schema) means: use the rules for this step
            self.on_fallback(_why(err))
            return self.fallback.evaluate(input)
        evaluation = Evaluation(verdict=j.verdict, actual=j.actual, reason=j.reason, by="ai")
        # A bug the deterministic checks already explain is theirs to report: they are reproducible, the AI is not.
        if j.verdict != "unexpected" or j.bug is None or input.detections:
            return evaluation, None
        return evaluation, Detection(
            oracle="ai-judge",
            rule=rule_of(j.bug.title),
            severity=j.bug.severity,
            title=j.bug.title,
            detail=f"{j.bug.detail}\n\nExpected: {input.step.action.expected or '(not stated)'}\nActual: {j.actual}\n"
            "Judged by AI: confirm before filing.",
            url=input.after.url,
            deterministic=False,
            business_rule=next((r.rule for r in input.business_rules if r.id == j.bug.business_rule), None),
        )


# ── shared ────────────────────────────────────────────────────────────────────────────────────────────────────────


def ask_openai(client: Any, model: str, system: str, user: str) -> Any:
    res = client.chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={"type": "json_object"},
    )
    return json.loads(res.choices[0].message.content or "")


def _why(err: Exception) -> str:
    return ("; ".join(e["msg"] for e in err.errors()) if isinstance(err, ValidationError) else str(err))[:200]
