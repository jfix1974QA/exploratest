import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from exploratest.config import InputGroup, load_catalog, load_profile, plan_charters
from exploratest.deciders import (
    SYSTEM_PROMPT,
    DecideInput,
    HeuristicDecider,
    LlmDecider,
    boundary_values,
    build_user_prompt,
    charter_keywords,
    groups_for_field,
    hash_seed,
    rng,
    valid_value,
)
from exploratest.models import Click, Done, Fill, Goto, Observation, PageElement

ROOT = Path(__file__).resolve().parents[2]
CHARTERS = {c.id: c for c in plan_charters(load_catalog(ROOT)[0], load_profile("demo-shop", ROOT, {}), "full")}


def obs(*elements: PageElement, status: str = "ok") -> Observation:
    return Observation(url="http://127.0.0.1:4400/cart", title="Cart", status=status, elements=list(elements), text="Your cart")  # type: ignore[arg-type]


QTY = PageElement(ref=1, role="spinbutton", name="Quantity", form=0, input_type="number", min=1, max=10)
CODE = PageElement(ref=2, role="textbox", name="Discount code", form=1, input_type="text")
APPLY = PageElement(ref=3, role="button", name="Apply", form=1, submits=True)
HOME = PageElement(ref=4, role="link", name="Home", href="http://127.0.0.1:4400/")


def test_random_numbers_match_the_original_typescript_generator() -> None:
    # values from the TypeScript mulberry32 and FNV-1a, so seeded runs explore the same way after the port
    r = rng(5)
    assert [r(), r(), r()] == [0.6897749109193683, 0.7727432732935995, 0.21976301027461886]
    assert hash_seed(5, "cart-quantity-boundaries") == 1722147565
    assert hash_seed(1, "landmark-navigation", "persona") == 341446601


def test_boundary_values_and_field_matching() -> None:
    assert boundary_values(QTY) == ["0", "1", "10", "11"]
    assert boundary_values(CODE) == []
    groups = [InputGroup(set="test_data.discount_codes", values=["SAVE10"]), InputGroup(set="boundary_numbers", values=["0", "1", "-1"])]
    assert [g.set for g in groups_for_field(CODE, groups)] == ["test_data.discount_codes"]
    assert [g.set for g in groups_for_field(QTY, groups)] == ["boundary_numbers"]
    assert valid_value(CODE, groups) == "SAVE10"
    assert valid_value(QTY, groups) == "1"
    assert valid_value(PageElement(ref=9, role="textbox", name="Email", input_type="email"), []) == "buyer@example.test"
    assert "discount" in charter_keywords(CHARTERS["discount-lifecycle"])


def test_heuristic_decider_fills_a_whole_form_then_submits_it() -> None:
    d = HeuristicDecider(seed=7)
    inputs = [InputGroup(set="test_data.discount_codes", values=["SAVE10"])]
    actions = []
    o = obs(CODE, APPLY, HOME)
    for _ in range(12):
        a = d.decide(DecideInput(charter=CHARTERS["discount-lifecycle"], observation=o, history=[], inputs=inputs, steps_left=10))
        actions.append(a)
    assert any(isinstance(a, Fill) and a.ref == 2 for a in actions)
    fills = [i for i, a in enumerate(actions) if isinstance(a, Fill)]
    assert all(isinstance(actions[i + 1], Click) and actions[i + 1].ref == 3 for i in fills if i + 1 < len(actions))


def test_heuristic_decider_stops_on_captcha_and_when_out_of_steps() -> None:
    d = HeuristicDecider(seed=1)
    c = CHARTERS["landmark-navigation"]
    assert isinstance(d.decide(DecideInput(charter=c, observation=obs(HOME), history=[], inputs=[], steps_left=0)), Done)
    stop = d.decide(DecideInput(charter=c, observation=obs(HOME, status="blocked-captcha"), history=[], inputs=[], steps_left=5))
    assert isinstance(stop, Done) and "CAPTCHA" in stop.reason


def test_heuristic_decider_is_reproducible() -> None:
    def run(seed: int) -> list[str]:
        d = HeuristicDecider(seed)
        o = obs(QTY, PageElement(ref=5, role="button", name="Add", form=0, submits=True), HOME, CODE, APPLY)
        inp = [InputGroup(set="boundary_numbers", values=["0", "11", "-1"])]
        return [
            d.decide(
                DecideInput(charter=CHARTERS["cart-quantity-boundaries"], observation=o, history=[], inputs=inp, steps_left=9)
            ).model_dump_json()
            for _ in range(15)
        ]

    assert run(3) == run(3)
    assert run(3) != run(4)


class FakeOpenAI:
    """Stands in for openai.OpenAI: returns the scripted replies and records the requests."""

    def __init__(self, *replies: str | Exception) -> None:
        self.replies = list(replies)
        self.requests: list[dict[str, Any]] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs: Any) -> Any:
        self.requests.append(kwargs)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=reply))])


def llm(*replies: str | Exception) -> tuple[LlmDecider, FakeOpenAI, list[str]]:
    client, reasons = FakeOpenAI(*replies), []
    return LlmDecider(client, "test-model", HeuristicDecider(1), reasons.append), client, reasons


def ask(d: LlmDecider) -> Any:
    return d.decide(
        DecideInput(charter=CHARTERS["discount-lifecycle"], observation=obs(CODE, APPLY, HOME), history=[], inputs=[], steps_left=5)
    )


def test_llm_decider_sends_the_charter_and_page_and_uses_the_models_action() -> None:
    d, client, reasons = llm(json.dumps({"type": "fill", "ref": 2, "value": "SAVE10", "reason": "valid code"}))
    action = ask(d)
    assert action == Fill(ref=2, value="SAVE10", reason="valid code")
    req = client.requests[0]
    assert req["model"] == "test-model" and req["response_format"] == {"type": "json_object"}
    assert req["messages"][0]["content"] == SYSTEM_PROMPT
    assert "CHARTER: Explore discount codes" in req["messages"][1]["content"]
    assert '[2] textbox "Discount code"' in req["messages"][1]["content"]
    assert reasons == []


def test_llm_decider_falls_back_when_the_reply_is_unusable() -> None:
    for reply in [
        "not json",
        json.dumps({"type": "click", "ref": 99, "reason": "made up"}),
        json.dumps({"type": "goto", "path": "https://evil.test/", "reason": "leave"}),
        json.dumps({"type": "goto", "path": "//evil.test/", "reason": "leave"}),
        json.dumps({"type": "explode", "reason": "?"}),
        RuntimeError("rate limited"),
    ]:
        d, _, reasons = llm(reply)
        action = ask(d)
        assert len(reasons) == 1, reply
        assert not (isinstance(action, Goto) and "evil" in action.path)


def test_prompt_lists_recent_steps_and_findings() -> None:
    text = build_user_prompt(
        DecideInput(
            charter=CHARTERS["cart-quantity-boundaries"],
            observation=obs(QTY),
            history=[],
            inputs=[],
            steps_left=3,
            persona="bargain-hunter",
        )
    )
    assert "Persona: bargain-hunter." in text and "Steps left: 3" in text and "(none yet)" in text
