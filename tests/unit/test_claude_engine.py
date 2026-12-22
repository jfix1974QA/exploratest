"""The Claude engine for ParaBank, with a scripted client: no request leaves the computer."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from exploratest.analysis import AnalyseInput, EvaluateInput
from exploratest.claude_engine import ClaudeEngine, connect, pack_tests_for
from exploratest.config import AiSettings, BusinessRule, ConfigError, load_catalog, load_profile, plan_charters
from exploratest.deciders import DecideInput, HeuristicDecider
from exploratest.models import Click, Detection, Done, Fill, Observation, PageElement, Step
from exploratest.reports import _hypotheses
from exploratest.testpack import read_test_pack

ROOT = Path(__file__).resolve().parents[2]
URL = "http://127.0.0.1/parabank/transfer.htm"
SETTINGS = AiSettings(provider="claude")
RULES = [BusinessRule(id="enough-money", rule="A transfer larger than the balance is refused.")]
AMOUNT = PageElement(ref=1, role="textbox", name="amount", form=0)
SEND = PageElement(ref=2, role="button", name="Transfer", form=0, submits=True)


def page(text: str = "Transfer Funds", status: Any = "ok") -> Observation:
    return Observation(url=URL, title="Bank", status=status, elements=[AMOUNT, SEND], text=text)


def plan(**action: Any) -> dict[str, Any]:
    parts = {"type": "fill", "ref": 1, "value": "-1", "path": None, "reason": "negative amount", "expected": "It is refused."}
    return {
        "opportunity": "Try a negative transfer",
        "hypothesis": "A negative amount may be accepted",
        "test_id": "TRF-1",
        "action": parts | action,
    }


def judged(**parts: Any) -> dict[str, Any]:
    base = {
        "verdict": "as-expected",
        "actual": "Refused.",
        "reason": "A message shows.",
        "hypothesis": "ruled-out",
        "pack_test": "met",
        "bug": None,
    }
    return base | parts


BUG = {
    "title": "A transfer above the balance is accepted",
    "severity": "sev-high",
    "detail": "It went through.",
    "business_rule": "enough-money",
}
TEST = {
    "id": "TRF-1",
    "test": "Negative transfer",
    "steps": ["Enter -1", "Transfer"],
    "expected": "The transfer is refused.",
    "charters": ["c"],
}


class FakeClaude:
    def __init__(self, *replies: Any) -> None:
        self.replies, self.requests = list(replies), []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kwargs: Any) -> Any:
        self.requests.append(kwargs)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        text, stop = reply if isinstance(reply, tuple) else (json.dumps(reply), "end_turn")
        usage = SimpleNamespace(input_tokens=10, cache_creation_input_tokens=5, cache_read_input_tokens=None, output_tokens=3)
        return SimpleNamespace(
            content=[SimpleNamespace(type="thinking"), SimpleNamespace(type="text", text=text)], stop_reason=stop, usage=usage
        )


@pytest.fixture(scope="module")
def charter() -> Any:
    profile = load_profile("parabank", ROOT, {})
    return plan_charters(load_catalog(ROOT)[0], profile, "short", ["bank-transfer-boundaries"])[0]


def engine(charter: Any, *replies: Any) -> tuple[ClaudeEngine, FakeClaude, list[str]]:
    client, lines = FakeClaude(*replies), []
    return ClaudeEngine(client, SETTINGS, charter, HeuristicDecider(1), rules=RULES, tests=[TEST], log=lines.append), client, lines


def decide(e: ClaudeEngine, charter: Any, seen: Observation, steps_left: int = 5) -> Any:
    e.analyse(AnalyseInput(charter, seen, [], steps_left))
    return e.decide(DecideInput(charter=charter, observation=seen, history=[], inputs=[], steps_left=steps_left))


def evaluated(e: ClaudeEngine, charter: Any, action: Any, detections: list[Detection] | None = None) -> Any:
    step = Step(index=1, action=action, code="page.x()", url_before=URL, url_after=URL, hypothesis=e.hypothesis)
    return e.evaluate(
        EvaluateInput(charter=charter, step=step, before=page(), after=page("Done"), detections=detections or [], signals=[], changes=[], business_rules=RULES)
    )  # fmt: skip


def test_plans_a_step_with_a_hypothesis_and_the_pack_test_it_serves(charter: Any) -> None:
    e, client, _ = engine(charter, plan())
    seen = page("Go to transfer.htm;jsessionid=SECRETSESSION now")
    action = decide(e, charter, seen)
    assert isinstance(action, Fill) and (action.ref, action.value, action.expected) == (1, "-1", "It is refused.")
    assert e.hypothesis and e.hypothesis.statement == "A negative amount may be accepted"
    assert (e.hypothesis.test_id, e.hypothesis.expected_result) == ("TRF-1", "The transfer is refused.")
    [sent] = client.requests
    assert sent["model"] == "claude-opus-5-6" and sent["output_config"]["effort"] == "medium" and sent["fallbacks"] == "default"
    assert "Expected result: The transfer is refused." in sent["system"][0]["text"] and "enough-money" in sent["system"][0]["text"]
    assert "SECRETSESSION" not in json.dumps(sent)
    assert "1 requests, 15 input and 3 output tokens" in e.usage()


@pytest.mark.parametrize(
    "reply",
    [
        plan(ref=99),
        plan(type="goto", ref=None, value=None, path="//evil.example"),
        plan(type="click", ref=None),
        ("", "refusal"),
        ('{"opportunity"', "max_tokens"),
        ("{}", "schema_enforcement_failed"),
        RuntimeError("down"),
    ],
)
def test_an_unusable_plan_uses_the_rules_and_states_no_hypothesis(charter: Any, reply: Any) -> None:
    e, _, lines = engine(charter, reply)
    assert decide(e, charter, page()) is not None
    assert e.hypothesis is None and "step planned by rules" in lines[0]
    evaluation, bug = evaluated(e, charter, Click(ref=2, reason=""))
    assert evaluation.by == "rules" and bug is None


def test_stops_asking_after_three_failures_and_says_so_once(charter: Any) -> None:
    e, client, lines = engine(charter, *[RuntimeError("down")] * 3)
    for _ in range(6):
        decide(e, charter, page())
    assert len(client.requests) == 3
    assert sum("rest of this session uses the offline rules" in line for line in lines) == 1 and len(lines) == 4


def test_no_request_for_a_captcha_and_no_step_past_the_budget(charter: Any) -> None:
    e, client, _ = engine(charter, plan())
    assert isinstance(decide(e, charter, page(status="blocked-captcha")), Done) and not client.requests
    assert isinstance(decide(e, charter, page(), steps_left=0), Done)


def test_compares_the_result_with_the_pack_and_marks_a_bug_for_review(charter: Any) -> None:
    wrong = judged(verdict="unexpected", actual="Accepted.", hypothesis="confirmed", pack_test="not-met", bug=BUG)
    e, client, _ = engine(charter, plan(), wrong, wrong, judged())
    action = decide(e, charter, page())
    evaluation, bug = evaluated(e, charter, action)
    assert (evaluation.by, evaluation.hypothesis, evaluation.pack_test) == ("ai", "confirmed", "not-met")
    assert bug and bug.oracle == "ai-judge" and not bug.deterministic and bug.business_rule == RULES[0].rule
    assert "Hypothesis: A negative amount may be accepted" in bug.detail and "TRF-1 Negative transfer" in bug.detail
    asked = client.requests[1]["messages"][0]["content"]
    assert "HYPOTHESIS: A negative amount may be accepted" in asked and "Expected result: The transfer is refused." in asked
    # a problem that an automatic check found is reported once, by the check
    found = Detection(oracle="bank-math", rule="x", severity="sev-high", title="t", detail="d", url=URL)
    assert evaluated(e, charter, action, [found])[1] is None
    assert evaluated(e, charter, action)[1] is None


def test_the_pack_supplies_expected_results_for_every_banking_approach_it_links() -> None:
    sections = read_test_pack(ROOT, "parabank", load_catalog(ROOT)[0])
    tests = pack_tests_for(sections, "bank-transfer-boundaries")
    assert tests and all(t["expected"] and t["steps"] for t in tests)


def test_only_parabank_uses_claude_and_a_missing_key_is_explained() -> None:
    assert load_profile("parabank", ROOT, {}).ai == SETTINGS
    assert load_profile("demo-shop", ROOT, {}).ai is None
    assert load_profile("shopify-store", ROOT, {}).ai is None
    with pytest.raises(ConfigError, match="ANTHROPIC_API_KEY"):
        connect(SETTINGS, {})


def test_reports_list_each_hypothesis_once_with_its_clearest_result() -> None:
    idea = {"statement": "s", "testId": "TRF-1", "test": "Negative transfer", "expectedResult": "refused"}
    steps = [
        {"hypothesis": idea, "evaluation": {"hypothesis": "unclear", "packTest": "not-tested", "actual": "typed"}},
        {"hypothesis": idea, "evaluation": {"hypothesis": "confirmed", "packTest": "not-met", "actual": "accepted"}},
        {"hypothesis": idea, "evaluation": {"hypothesis": "ruled-out", "packTest": "met", "actual": "later"}},
        {"evaluation": {}},
    ]
    [h] = _hypotheses(steps)
    assert (h["result"], h["packTest"], h["actual"], h["testId"]) == ("confirmed", "not-met", "accepted", "TRF-1")
