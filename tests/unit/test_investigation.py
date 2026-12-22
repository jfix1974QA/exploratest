"""The agent's investigation abilities: state, risks, unusual behaviour, leads and defect candidates."""

from __future__ import annotations

from pathlib import Path

from exploratest.analysis import AnalyseInput, EvaluateInput, RuleAnalyser, _rules
from exploratest.config import BusinessRule, load_catalog, load_profile, plan_charters
from exploratest.investigation import (
    Lead,
    add_lead,
    defect_candidate,
    lead_from,
    page_risks,
    state_changes,
    summarise_state,
    take_lead,
    unusual_behaviour,
)
from exploratest.models import AppState, Click, Detection, Evaluation, Fill, Finding, Observation, PageElement, Step

ROOT = Path(__file__).resolve().parents[2]
CHARTERS = {c.id: c for c in plan_charters(load_catalog(ROOT)[0], load_profile("demo-shop", ROOT, {}), "full")}


def obs(url: str = "http://shop.test/cart", elements: list[PageElement] | None = None, text: str = "") -> Observation:
    return Observation(url=url, title="Cart", status="ok", elements=elements or [], text=text)


QTY = PageElement(ref=3, role="spinbutton", name="Quantity", form=0, min=1, max=99)
SUBMIT = PageElement(ref=4, role="button", name="Update", form=0, submits=True)


def fill_step(index: int = 1) -> Step:
    return Step(
        index=index,
        action=Fill(ref=3, value="0", reason="boundary"),
        code='page.get_by_role("spinbutton", name="Quantity", exact=True).fill("0")',
        url_before="http://shop.test/cart",
        url_after="http://shop.test/cart",
    )


def test_summarises_a_cart_and_any_other_json() -> None:
    cart = {"item_count": 2, "items": [{}], "items_subtotal_price": 2500, "total_price": 2000}
    assert summarise_state("cart", cart) == "2 item(s) in 1 line(s), subtotal 25.00, total 20.00"
    assert summarise_state("user", {"signedIn": False}) == '{"signedIn":false}'


def test_reports_how_the_state_changed() -> None:
    before = AppState(cookies=["cart"], data={"cart": "0 item(s)"})
    after = AppState(cookies=["cart", "discount"], data={"cart": "1 item(s)"})
    assert state_changes(before, after) == ["cart changed: 0 item(s) → 1 item(s)", "cookies set: discount"]
    assert state_changes(None, after) == []


def test_names_the_risky_areas_of_a_page() -> None:
    page = obs(elements=[QTY, PageElement(ref=5, role="textbox", name="Discount code", form=1)], text="Total £20.00")
    risks = page_risks(page)
    assert any(r.startswith("quantity") for r in risks)
    assert any(r.startswith("discount") for r in risks)
    assert "prices shown next to editable inputs: calculation integrity" in risks


def test_a_reported_problem_is_not_a_lead_but_unexplained_behaviour_is() -> None:
    unexpected = Evaluation(verdict="unexpected", actual="Total is negative", reason="", by="rules")
    assert unusual_behaviour(fill_step(), unexpected, [], [], reported=True) == []
    unclear = Evaluation(verdict="unclear", actual="The field holds 1", reason="", by="rules")
    assert unusual_behaviour(fill_step(), unclear, ["POST /cart answered 422"], []) == [
        "unclear: The field holds 1",
        "POST /cart answered 422",
    ]


def test_a_lead_names_the_field_behind_the_unusual_behaviour_and_is_followed_on_its_page() -> None:
    submit = Step(
        index=2, action=Click(ref=4, reason="submit"), code="…", url_before="http://shop.test/cart", url_after="http://shop.test/cart"
    )
    lead = lead_from(submit, [fill_step(), submit], ["POST /cart answered 422"])
    assert lead == Lead(reason="POST /cart answered 422", path="/cart", field="Quantity")
    leads = add_lead([], lead)
    assert add_lead(leads, lead) == leads  # no duplicates

    assert take_lead(leads, obs("http://shop.test/")) == (None, leads)  # another page
    taken, rest = take_lead(leads, obs(elements=[QTY, SUBMIT]))
    assert taken == lead and rest[0].tries_left == 1
    _, rest = take_lead(rest, obs(elements=[QTY, SUBMIT]))
    assert rest == []  # used up


def test_the_analyser_investigates_a_lead_first() -> None:
    lead = Lead(reason="POST /cart answered 422", path="/cart", field="Quantity")
    opportunity = RuleAnalyser().analyse(
        AnalyseInput(
            charter=CHARTERS["cart-quantity-boundaries"], observation=obs(elements=[QTY, SUBMIT]), history=[], steps_left=5, lead=lead
        )
    )
    assert opportunity.startswith("Investigate unusual behaviour on /cart (POST /cart answered 422)")
    assert '"Quantity"' in opportunity


def test_evaluation_names_the_business_rule_a_problem_breaks() -> None:
    profile = load_profile("demo-shop", ROOT, {})
    rule = profile.rule_for("cart-math", "total-not-negative")
    assert rule is not None and rule.id == "total-never-negative"
    assert profile.rule_for("http-5xx", "POST 500") is not None
    assert profile.state == {"cart": "/cart.js"}
    assert BusinessRule(id="x", rule="A rule.", checked_by=["cart-math"]).covers("cart-math", "anything")

    d = Detection(
        oracle="cart-math",
        rule="total-not-negative",
        severity="sev-high",
        title="Total is negative",
        detail="",
        url="http://shop.test/cart",
        business_rule=rule.rule,
    )
    ev = _rules(EvaluateInput(charter=CHARTERS["discount-lifecycle"], step=fill_step(), before=obs(), after=obs(), detections=[d]))
    assert ev.verdict == "unexpected" and ev.reason == "Breaks the business rule: A basket total is never negative."


def test_a_defect_candidate_has_reproduction_steps_and_evidence() -> None:
    step = fill_step().model_copy(update={"evaluation": Evaluation(verdict="unexpected", actual="Total is -10.00", reason="", by="rules")})
    f = Finding(
        oracle="cart-math",
        rule="total-not-negative",
        severity="sev-high",
        title="Total is negative",
        detail="Total is negative: -10.00",
        url="http://shop.test/cart",
        fingerprint="fp-1234abcd",
        charter_id="cart-quantity-boundaries",
        steps=[step],
        business_rule="A basket total is never negative.",
        expected="The field accepts 0, or rejects it with a clear message.",
        actual="Total is -10.00",
        network=["POST /cart/update → 200 12 ms"],
        console=["[warning] slow"],
        state=AppState(data={"cart": "0 item(s), total -10.00"}),
    )
    md = defect_candidate(f, "Demo Shop", {"Screenshot": "sessions/x/screenshots/fp-1234abcd.png"})
    for part in (
        "# Defect candidate: Total is negative",
        "| **Severity** | High |",
        "| **Business rule broken** | A basket total is never negative. |",
        "## Steps to reproduce",
        "| 1 |",
        "Total is -10.00",
        "POST /cart/update → 200 12 ms",
        "- cart: 0 item(s), total -10.00",
        "`sessions/x/screenshots/fp-1234abcd.png`",
    ):
        assert part in md, part
