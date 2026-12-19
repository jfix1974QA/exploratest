"""The analyse, expected-behaviour and evaluate stages of the exploratory testing loop."""

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from exploratest.analysis import (
    EVALUATE_PROMPT,
    AnalyseInput,
    EvaluateInput,
    LlmAnalyser,
    LlmEvaluator,
    RuleAnalyser,
    RuleEvaluator,
    build_evaluate_prompt,
    expected_for,
)
from exploratest.config import load_catalog, load_profile, plan_charters
from exploratest.models import Back, Click, Detection, Fill, Goto, Observation, PageElement, Step

ROOT = Path(__file__).resolve().parents[2]
CHARTER = next(c for c in plan_charters(load_catalog(ROOT)[0], load_profile("demo-shop", ROOT, {}), "full") if c.id == "discount-lifecycle")

CODE = PageElement(ref=2, role="textbox", name="Discount code", form=1, input_type="text")
APPLY = PageElement(ref=3, role="button", name="Apply", form=1, submits=True)
ABOUT = PageElement(ref=4, role="link", name="About", href="http://127.0.0.1:4400/about")


def page(url: str = "http://127.0.0.1:4400/cart", *elements: PageElement, text: str = "Your cart", status: str = "ok") -> Observation:
    return Observation(url=url, title="Shop", status=status, elements=list(elements), text=text)  # type: ignore[arg-type]


def step(action: Any, ok: bool = True, url_after: str = "http://127.0.0.1:4400/cart") -> Step:
    return Step(
        index=1,
        action=action,
        code="page.go_back()",
        url_before="http://127.0.0.1:4400/cart",
        url_after=url_after,
        ok=ok,
        error=None if ok else "Timeout",
    )


class FakeOpenAI:
    def __init__(self, *replies: Any) -> None:
        self.replies = list(replies)
        self.prompts: list[list[dict]] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs: Any) -> Any:
        self.prompts.append(kwargs["messages"])
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        content = reply if isinstance(reply, str) else json.dumps(reply)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


# ── analyse ──


def test_rule_analysis_points_at_untested_inputs_then_unvisited_pages_then_state_changes() -> None:
    a = RuleAnalyser()
    here = page("http://127.0.0.1:4400/cart", CODE, ABOUT)
    assert '"Discount code"' in a.analyse(AnalyseInput(CHARTER, here, [], 10))
    tried = [step(Fill(ref=2, value="SAVE10", reason=""))]
    assert '"About"' in a.analyse(AnalyseInput(CHARTER, here, tried, 9))
    visited = [*tried, step(Click(ref=4, reason=""), url_after="http://127.0.0.1:4400/about")]
    assert "change state" in a.analyse(AnalyseInput(CHARTER, here, visited, 8))
    assert "CAPTCHA" in a.analyse(AnalyseInput(CHARTER, page(status="blocked-captcha"), [], 8))


def test_ai_analysis_names_the_opportunity_and_falls_back_to_rules_when_unusable() -> None:
    reasons: list[str] = []
    client = FakeOpenAI({"opportunity": "Apply SAVE10 to an empty cart: the discount may not be re-validated"}, "not json")
    a = LlmAnalyser(client, "m", RuleAnalyser(), reasons.append)
    here = page("http://127.0.0.1:4400/cart", CODE)
    assert a.analyse(AnalyseInput(CHARTER, here, [], 10)).startswith("Apply SAVE10")
    assert "Identify the next testing opportunity." in client.prompts[0][1]["content"]
    assert '"Discount code"' in a.analyse(AnalyseInput(CHARTER, here, [], 10))  # rules used for the unusable reply
    assert len(reasons) == 1


# ── expected behaviour ──


def test_every_action_gets_an_expected_behaviour() -> None:
    here = page("http://127.0.0.1:4400/cart", CODE, APPLY, ABOUT)
    assert expected_for(Click(ref=4, reason=""), here) == "Opens /about without errors."
    assert "form is submitted" in expected_for(Click(ref=3, reason=""), here)
    assert expected_for(Fill(ref=2, value="-1", reason=""), here) == 'The field accepts "-1", or rejects it with a clear message.'
    assert expected_for(Goto(path="/cart", reason=""), here) == "/cart loads without errors."
    assert "previous page" in expected_for(Back(reason=""), here)


# ── evaluate ──


def test_rule_evaluation_compares_actual_with_expected() -> None:
    r = RuleEvaluator()
    before = page("http://127.0.0.1:4400/", ABOUT)
    click = step(Click(ref=4, reason="", expected="Opens /about without errors."), url_after="http://127.0.0.1:4400/about")
    ev, bug = r.evaluate(EvaluateInput(CHARTER, click, before, page("http://127.0.0.1:4400/about"), []))
    assert (ev.verdict, ev.by, bug) == ("as-expected", "rules", None)
    ev, _ = r.evaluate(EvaluateInput(CHARTER, click, before, page("http://127.0.0.1:4400/login"), []))
    assert ev.verdict == "unclear" and "Expected /about" in ev.actual
    js_error = Detection(oracle="page-errors", rule="r", severity="sev-medium", title="Uncaught TypeError", detail="", url="http://x/about")
    ev, bug = r.evaluate(EvaluateInput(CHARTER, click, before, page("http://127.0.0.1:4400/about"), [js_error]))
    assert ev.verdict == "unexpected" and ev.actual == "Uncaught TypeError" and bug is None
    ev, _ = r.evaluate(EvaluateInput(CHARTER, step(Back(reason=""), ok=False), before, before, []))
    assert ev.verdict == "unclear" and "could not be done" in ev.actual
    qty = PageElement(ref=2, role="spinbutton", name="Qty", value="")
    ev, _ = r.evaluate(
        EvaluateInput(CHARTER, step(Fill(ref=2, value="abc", reason="")), before, page("http://127.0.0.1:4400/cart", qty), [])
    )
    assert ev.verdict == "unclear" and 'holds ""' in ev.actual


def test_ai_evaluation_reports_a_bug_for_review_that_never_becomes_deterministic() -> None:
    judgement = {
        "verdict": "unexpected",
        "actual": "The cart still shows 10% off after it was emptied",
        "reason": "An empty cart cannot have a discount",
        "bug": {
            "title": "Discount stays applied to an empty cart",
            "severity": "sev-high",
            "detail": "Empty the cart after applying SAVE10.",
        },
    }
    client = FakeOpenAI(judgement, judgement)
    e = LlmEvaluator(client, "m", RuleEvaluator())
    s = step(Click(ref=3, reason="", expected="The form is submitted"))
    ev, bug = e.evaluate(EvaluateInput(CHARTER, s.model_copy(update={"opportunity": "empty the cart"}), page(), page(), []))
    assert (ev.verdict, ev.by) == ("unexpected", "ai")
    assert bug is not None and bug.oracle == "ai-judge" and not bug.deterministic and bug.severity == "sev-high"
    assert "Expected: The form is submitted" in bug.detail and "confirm before filing" in bug.detail
    assert client.prompts[0][0]["content"] == EVALUATE_PROMPT
    assert "TESTING OPPORTUNITY: empty the cart" in client.prompts[0][1]["content"]
    # a problem the deterministic checks found is theirs to report: no AI duplicate
    js_error = Detection(oracle="page-errors", rule="r", severity="sev-medium", title="Uncaught TypeError", detail="", url="http://x")
    _, bug = e.evaluate(EvaluateInput(CHARTER, s, page(), page(), [js_error]))
    assert bug is None


def test_ai_evaluation_falls_back_to_rules_for_an_unusable_reply() -> None:
    reasons: list[str] = []
    e = LlmEvaluator(FakeOpenAI({"verdict": "maybe"}, RuntimeError("rate limited")), "m", RuleEvaluator(), reasons.append)
    for _ in range(2):
        ev, bug = e.evaluate(EvaluateInput(CHARTER, step(Back(reason="")), page(), page(), []))
        assert (ev.by, bug) == ("rules", None)
    assert len(reasons) == 2 and "rate limited" in reasons[1]


def test_the_evaluate_prompt_shows_expected_actual_and_known_problems() -> None:
    s = step(Fill(ref=2, value="-1", reason="", expected="Rejected with a message")).model_copy(update={"opportunity": "negative quantity"})
    d = Detection(oracle="http-5xx", rule="r", severity="sev-high", title="Server error 500", detail="", url="http://x")
    prompt = build_evaluate_prompt(EvaluateInput(CHARTER, s, page(text="before text"), page(text="after text"), [d]))
    for part in (
        "EXPECTED: Rejected with a message",
        "before text",
        "after text",
        "deterministic checks after this step: Server error 500",
    ):
        assert part in prompt
