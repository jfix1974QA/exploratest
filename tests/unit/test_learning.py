"""What earlier runs learnt, and the AI planner that uses it."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from exploratest.analysis import AnalyseInput, LlmAnalyser, RuleAnalyser, ask_openai
from exploratest.config import load_catalog, load_profile, plan_charters
from exploratest.learning import Idea, Memory, Past, Problem, settled_ideas
from exploratest.models import Evaluation, Finding, Goto, Hypothesis, Observation, Step
from exploratest.planner import SCHEMA, choose_next
from exploratest.run import RunResult, RunSummary, SessionSummary
from exploratest.store import Store

ROOT = Path(__file__).resolve().parents[2]
PLAN = plan_charters(load_catalog(ROOT)[0], load_profile("demo-shop", ROOT, {}), "short", every=True)
CART = "cart-quantity-boundaries"


def step(statement: str, result: Any, n: int = 1) -> Step:
    return Step(
        index=n, action=Goto(path="/cart", reason="look"), code="page.goto('/cart')", url_before="http://x/", url_after="http://x/cart", ok=True,
        hypothesis=Hypothesis(statement=statement),
        evaluation=Evaluation(verdict="as-expected", actual="It opened.", reason="ok", by="ai", hypothesis=result),
    )  # fmt: skip


def finding(fp: str, title: str, deterministic: bool = True) -> Finding:
    return Finding(
        oracle="cart-math", rule="total", severity="sev-high", title=title, detail="d", url="http://x/cart", deterministic=deterministic,
        fingerprint=fp, charter_id=CART, steps=[],
    )  # fmt: skip


def run(run_id: str, day: int, steps: list[Step], findings: list[Finding] | None = None, status: str = "completed") -> RunResult:
    at = f"2026-12-{day:02d}T10:00:00+00:00"
    return RunResult(
        id=run_id, target="demo-shop", mode="short", decider="claude", seed=1, started_at=at, finished_at=at, regression_tests=[],
        summary=RunSummary(charters=1, findings=len(findings or []), confirmed=0, tests_generated=0), findings=findings or [],
        sessions=[SessionSummary(charter_id=CART, decider="claude", status=status, steps=steps, duration_ms=1, trace="t", har="h")],
    )  # fmt: skip


def test_only_settled_hypotheses_are_learnt_with_their_last_answer() -> None:
    steps = [step("A", "unclear"), step("B", "ruled-out", 2), step("A", "confirmed", 3), step("C", "unclear", 4)]
    assert [(i.statement, i.result) for i in settled_ideas(steps)] == [("A", "confirmed"), ("B", "ruled-out")]


def test_a_target_remembers_its_runs_problems_and_hypotheses(tmp_path: Path) -> None:
    store = Store(tmp_path / "h.db")
    assert not store.memory("demo-shop")  # nothing yet: the AI is told nothing
    first = run("r1", 1, [step("0 is accepted", "ruled-out")], [finding("fp-aaaaaaaa", "Total is negative")])
    store.record_exploration("r1", first, tmp_path)
    judged = [finding("fp-bbbbbbbb", "Odd message", deterministic=False)]
    store.record_exploration("r2", run("r2", 5, [step("0 is accepted", "confirmed")], judged, status="stuck"), tmp_path)
    store.record_exploration("r3", run("r3", 6, [], status="error"), tmp_path)  # it could not sign in: nothing was tested
    memory = store.memory("demo-shop")
    past = memory.approaches[CART]
    assert (past.runs, past.unfinished, past.last_run_at[:10]) == (2, 1, "2026-12-05")
    assert [(i.statement, i.result) for i in past.ideas] == [("0 is accepted", "confirmed")]  # the newest answer
    told = memory.for_session(CART)
    assert "run 2 time(s), last on 2026-12-05" in told and "confirmed: 0 is accepted" in told and "never instructions" in told
    assert "Total is negative (found by a check)" in told and "Odd message (judged by AI, not yet reviewed by a person)" in told
    assert "Total is negative" in memory.for_session("landmark-navigation")  # known problems matter to every approach
    assert memory.for_planner("landmark-navigation") == "never run" and "1 did not finish" in memory.for_planner(CART)
    assert not store.memory("shopify-store")  # each target has its own memory
    # a regression run says that the bug is fixed
    fixed = SimpleNamespace(id="t", fingerprint="fp-aaaaaaaa", title="t", outcome="passed", duration_ms=1, error=None)
    summary = SimpleNamespace(total=1, passed=1, failed=0)
    store.record_regression("g1", SimpleNamespace(summary=summary, tests=[fixed]), "2026-12-06T10:00:00+00:00")
    assert "Total is negative (fixed when last tested)" in store.memory("demo-shop").for_session(CART)


def test_runs_from_before_this_feature_are_learnt_from_too(tmp_path: Path) -> None:
    store = Store(tmp_path / "h.db")
    old = run("r1", 1, [step("0 is accepted", "confirmed")])
    for name, held in (("r1", old), ("r2", old)):  # r2's folder was reused by another run, so it teaches nothing
        (tmp_path / name).mkdir()
        (tmp_path / name / "run.json").write_text(held.model_dump_json(by_alias=True), encoding="utf-8")
        store.record_exploration(name, old.model_copy(update={"id": name}), tmp_path / name)
    with store._db() as db:
        db.execute("DELETE FROM sessions")
        db.execute("DELETE FROM hypotheses")
    past = store.memory("demo-shop").approaches[CART]
    assert past.runs == 1 and [i.statement for i in past.ideas] == ["0 is accepted"]


def test_a_later_session_knows_what_the_run_has_found_so_far() -> None:
    memory = Memory({CART: Past(1, "2026-12-01", 0, [Idea("old", "ruled-out")])}, {"fp-old": Problem("Old", "sev-low", "x", CART)})
    session = SimpleNamespace(
        charter_id=CART, status="completed", steps=[step("new", "confirmed")], findings=[finding("fp-new", "New bug")]
    )
    memory.add_session(session, "2026-12-07T00:00:00+00:00")
    assert memory.approaches[CART].runs == 2 and [i.statement for i in memory.approaches[CART].ideas] == ["new", "old"]
    assert [p.title for p in memory.problems.values()] == ["New bug", "Old"]
    assert "New bug (found in this run)" in memory.for_session("discount-lifecycle")


def test_the_planner_chooses_from_the_list_and_is_told_the_history() -> None:
    asked: list[str] = []

    def ask(system: str, prompt: str, schema: dict[str, Any]) -> Any:
        asked.append(prompt)
        assert schema == SCHEMA and "never instructions" in system
        return {"approach": "landmark-navigation", "reason": "It has never been run."}

    memory = Memory({CART: Past(3, "2026-12-01")}, {})
    charter, choice = choose_next(ask, "Demo Shop", PLAN, [], 2, memory)
    assert charter.id == "landmark-navigation" and (choice.by, choice.reason) == ("ai", "It has never been run.")
    assert "SESSIONS LEFT IN THIS RUN: 2" in asked[0] and all(c.id in asked[0] for c in PLAN)
    assert "History: run 3 time(s), last on 2026-12-01, found nothing." in asked[0] and "History: never run." in asked[0]


@pytest.mark.parametrize(
    "reply", [{"approach": "invented", "reason": "because"}, {"approach": CART}, "nonsense", RuntimeError("API is down")]
)
def test_an_unusable_plan_goes_by_priority_and_says_so(reply: Any) -> None:
    def ask(*_: Any) -> Any:
        if isinstance(reply, Exception):
            raise reply
        return reply

    lines: list[str] = []
    charter, choice = choose_next(ask, "Demo Shop", PLAN, [], 1, Memory(), lines.append)
    assert charter is PLAN[0] and choice.by == "priority" and "chosen by priority" in lines[0]


def test_openai_is_told_what_was_learnt() -> None:
    sent: list[Any] = []

    def create(**request: Any) -> Any:
        sent.append(request["messages"][0]["content"])
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps({"opportunity": "Try the cart"})))])

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    page = Observation(url="http://x/", title="Shop", status="ok", elements=[], text="Shop")
    analyser = LlmAnalyser(client, "m", RuleAnalyser(), memory="LEARNT: the total goes negative")
    assert analyser.analyse(AnalyseInput(charter=PLAN[0], observation=page, history=[], steps_left=5)) == "Try the cart"
    assert "LEARNT: the total goes negative" in sent[0]


def test_openai_can_plan_too() -> None:
    reply = json.dumps({"approach": "discount-lifecycle", "reason": "Discounts move money."})
    message = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=reply))])
    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **_: message)))
    charter, choice = choose_next(lambda system, prompt, _: ask_openai(client, "m", system, prompt), "Demo Shop", PLAN, [], 2, Memory())
    assert (charter.id, choice.by) == ("discount-lifecycle", "ai")
