"""Data passed between the agent, the oracles, the run and the web app. JSON uses camelCase keys."""

from __future__ import annotations

import hashlib
import re
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

Severity = Literal["sev-critical", "sev-high", "sev-medium", "sev-low"]
SEVERITY_ORDER: dict[str, int] = {"sev-critical": 0, "sev-high": 1, "sev-medium": 2, "sev-low": 3}
ElementRole = Literal["link", "button", "textbox", "spinbutton", "checkbox", "radio", "combobox"]


class Model(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    def to_json(self) -> dict:
        return self.model_dump(by_alias=True, exclude_none=True, mode="json")


class PageElement(Model):
    ref: int
    role: ElementRole
    name: str
    form: int = -1
    """Index of the containing form on the page, or -1."""
    input_type: str | None = None
    value: str | None = None
    min: float | None = None
    max: float | None = None
    href: str | None = None
    submits: bool = False
    options: list[str] | None = None
    """The choices of a drop-down list, as shown."""
    locator: str = ""
    """Replayable Playwright (Python) locator expression, e.g. page.get_by_role("button", name="Apply", exact=True)."""


class AppState(Model):
    """Application state behind the page: what a tester checks in the browser's developer tools."""

    cookies: list[str] = []
    """Cookie names (never values: they can hold session tokens)."""
    storage: list[str] = []
    """localStorage keys."""
    data: dict[str, str] = {}
    """Named application data read from the target's state endpoints, summarised (e.g. cart: "2 items, total 25.00")."""


class Observation(Model):
    url: str
    title: str
    status: Literal["ok", "blocked-captcha"]
    elements: list[PageElement]
    text: str
    """First part of the visible text, for the LLM decider."""
    state: AppState | None = None


class Click(Model):
    type: Literal["click"] = "click"
    ref: int
    double: bool = False
    """Clicks twice quickly, as an impatient customer does."""
    reason: str
    expected: str | None = None
    """What a tester expects to happen when the action is done; the evaluate stage compares it with what happened."""


class Fill(Model):
    type: Literal["fill"] = "fill"
    ref: int
    value: str
    reason: str
    expected: str | None = None
    """What a tester expects to happen when the action is done; the evaluate stage compares it with what happened."""


class Goto(Model):
    type: Literal["goto"] = "goto"
    path: str
    reason: str
    expected: str | None = None
    """What a tester expects to happen when the action is done; the evaluate stage compares it with what happened."""


class Back(Model):
    type: Literal["back"] = "back"
    reason: str
    expected: str | None = None
    """What a tester expects to happen when the action is done; the evaluate stage compares it with what happened."""


class Done(Model):
    type: Literal["done"] = "done"
    reason: str
    expected: str | None = None
    """What a tester expects to happen when the action is done; the evaluate stage compares it with what happened."""


Action = Annotated[Click | Fill | Goto | Back | Done, Field(discriminator="type")]


Verdict = Literal["as-expected", "unexpected", "unclear"]


class Evaluation(Model):
    """The evaluate stage's judgement of one step: actual behaviour compared with the expected behaviour."""

    verdict: Verdict
    actual: str
    reason: str
    by: Literal["ai", "rules"]
    hypothesis: Literal["confirmed", "ruled-out", "unclear"] | None = None
    """Whether the step's hypothesis, a suspected problem, was seen."""
    pack_test: Literal["met", "not-met", "not-tested"] | None = None
    """Whether the step showed the expected result of the test pack's test."""


class Hypothesis(Model):
    """A problem that may exist, stated before the action that tries it."""

    statement: str
    test_id: str | None = None
    """The test of the target's exploratory test pack that it serves, with its title and expected result."""
    test: str | None = None
    expected_result: str | None = None


class Step(Model):
    index: int
    action: Action
    code: str
    """Replayable Playwright (Python) statement for this step."""
    url_before: str
    url_after: str
    ok: bool = True
    error: str | None = None
    opportunity: str | None = None
    """The testing opportunity the analyse stage chose for this step."""
    hypothesis: Hypothesis | None = None
    risks: list[str] = []
    """Risks and unusual behaviour the analyse stage saw before this step."""
    evaluation: Evaluation | None = None
    signals: list[str] = []
    """Unusual behaviour seen during this step (failed or slow requests, console warnings, state changes)."""


class Detection(Model):
    """A problem found by an oracle, before session context (steps, evidence) is attached."""

    oracle: str
    rule: str
    """Stable sub-key for deduplication, e.g. axe rule id or invariant name."""
    severity: Severity
    title: str
    detail: str
    url: str
    deterministic: bool = True
    location_key: str | None = None
    """Overrides the page path in the fingerprint, for problems that are not page-specific."""
    business_rule: str | None = None
    """The business rule this problem breaks, from the target's profile."""


class Finding(Detection):
    fingerprint: str
    charter_id: str
    steps: list[Step] = []
    """Steps up to and including the one that revealed the problem."""
    screenshot: str | None = None
    trace: str | None = None
    occurrences: int = 1
    expected: str | None = None
    """Expected behaviour of the step that revealed the problem."""
    actual: str | None = None
    console: list[str] = []
    """Console messages and page errors around the step that revealed the problem."""
    network: list[str] = []
    """Network requests around the step that revealed the problem (method, URL, status, time)."""
    state: AppState | None = None
    """Application state when the problem was found."""
    candidate: str | None = None
    """The defect candidate report (Markdown), relative to the run folder."""


_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f-]{27,}", re.I)


def normalize_path(url: str) -> str:
    """Path with volatile parts (numbers, ids) removed, so the same bug on /products/1 and /products/2 dedupes."""
    try:
        path = urlsplit(url).path
    except ValueError:
        return url
    return re.sub(r"\d+", ":n", _UUID.sub(":id", path))


def fingerprint(oracle: str, rule: str, url: str, location_key: str | None = None) -> str:
    key = f"{oracle}|{rule}|{location_key if location_key is not None else normalize_path(url)}"
    return "fp-" + hashlib.sha1(key.encode("utf-8"), usedforsecurity=False).hexdigest()[:8]


def fingerprint_of(d: Detection) -> str:
    return fingerprint(d.oracle, d.rule, d.url, d.location_key)
