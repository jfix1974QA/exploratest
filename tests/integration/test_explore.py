"""
Benchmark: the full agent (heuristic decider, fixed seed) against the Demo Shop. With planted bugs it must find
all five, and every bug must become a regression test that fails while the bug is there and passes once fixed.
"""

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from urllib.parse import urlsplit

import pytest

from exploratest.analysis import ANALYSE_PROMPT, EVALUATE_PROMPT
from exploratest.deciders import SYSTEM_PROMPT
from exploratest.harvest import harvest_run_dir
from exploratest.regression import list_regression_tests, run_regression
from exploratest.run import RunResult, run_exploration
from exploratest.store import Store

ROOT = Path(__file__).resolve().parents[2]
PLANTED = sorted(
    [
        "accessibility:label",  # B4
        "broken-links:404",  # B5
        "cart-math:empty-cart-total-zero",  # B1
        "cart-math:total-not-negative",  # B1
        "http-5xx:POST 500",  # B2
        'page-errors:TypeError: Cannot read properties of undefined (reading "")',  # B3
    ]
)

pytestmark = pytest.mark.slow


def quiet(_: str) -> None:
    pass


@pytest.fixture(scope="module")
def scratch(tmp_path_factory: pytest.TempPathFactory) -> SimpleNamespace:
    """Generated tests and history go to scratch folders, never into the repository."""
    base = tmp_path_factory.mktemp("explore")
    return SimpleNamespace(base=base, env={"EXPLORATEST_REGRESSION_DIR": str(base / "pack"), "EXPLORATEST_DB": str(base / "history.db")})


@pytest.fixture(scope="module")
def buggy_run(scratch: SimpleNamespace) -> tuple[RunResult, Path]:
    out = scratch.base / "run-bugs-on"
    env = {**scratch.env, "DEMO_SHOP_BUGS": "on"}
    result = run_exploration(target="demo-shop", mode="full", decider="heuristic", seed=5, out_dir=out, root=ROOT, env=env, log=quiet)
    return result, out


def test_finds_every_planted_bug_with_evidence(buggy_run: tuple[RunResult, Path], scratch: SimpleNamespace) -> None:
    result, out = buggy_run
    assert sorted({f"{f.oracle}:{f.rule}" for f in result.findings}) == PLANTED
    assert all(s.status == "completed" for s in result.sessions)
    for f in result.findings:
        assert f.screenshot and (out / f.screenshot).is_file()
        if f.oracle in ("cart-math", "http-5xx"):
            assert f.steps, "bugs that need interaction carry the steps that revealed them"
    for name in ("findings.json", "summary.json", "run.json"):
        assert (out / name).is_file()
    summary = result.summary.model_dump()
    assert summary.pop("around_tests") >= 6 * 3, "each bug gets tests around it: at least repeated, refresh and back, every check"
    assert summary == {"charters": 16, "findings": 6, "confirmed": 6, "tests_generated": 6}

    # Allure: one result per charter session, failed when it found bugs
    results = [json.loads(p.read_text(encoding="utf-8")) for p in (out / "allure-results").glob("*-result.json")]
    assert len(results) == 16  # one per charter session
    assert {r["status"] for r in results} <= {"passed", "failed"}

    # SQLite history: every bug recorded with its regression test
    bugs = Store(scratch.env["EXPLORATEST_DB"]).bugs("demo-shop")
    assert sorted(b["fingerprint"] for b in bugs) == sorted(f.fingerprint for f in result.findings)
    assert all(b["regression_test"] and b["times_seen"] == 1 for b in bugs)


def test_turns_each_bug_into_a_test_that_fails_while_the_bug_is_present_and_passes_once_fixed(
    buggy_run: tuple[RunResult, Path], scratch: SimpleNamespace
) -> None:
    result, out = buggy_run
    assert sorted(t.fingerprint for t in result.regression_tests) == sorted(f.fingerprint for f in result.findings)
    every = list_regression_tests(ROOT, scratch.env)
    tests = [t for t in every if "bug" in t.tags]
    around = [t for t in every if "around" in t.tags]
    assert len(tests) == 6 and len(around) == result.summary.around_tests
    assert all("demo-shop" in t.tags for t in every)
    assert {t.around_of for t in around} == {t.fingerprint for t in tests}, "every bug has tests around it"
    assert all(t.fingerprint is None for t in around), "a test around a bug never decides whether the bug is fixed"
    ids = [t.id for t in tests]

    buggy = run_regression(ids=ids, out_dir=scratch.base / "reg-on", root=ROOT, env={**scratch.env, "DEMO_SHOP_BUGS": "on"}, log=quiet)
    assert (buggy.summary.total, buggy.summary.failed, buggy.summary.passed) == (6, 6, 0)
    for t in buggy.tests:
        assert t.error and "is still present" in t.error, t.title

    fixed = run_regression(ids=ids, out_dir=scratch.base / "reg-off", root=ROOT, env={**scratch.env, "DEMO_SHOP_BUGS": "off"}, log=quiet)
    assert (fixed.summary.total, fixed.summary.passed, fixed.summary.failed) == (6, 6, 0)
    assert list((scratch.base / "reg-off" / "allure-results").glob("*-result.json")), "allure-pytest writes results"

    # once the bugs are fixed, nothing around them is broken either (a variant the page does not offer is skipped)
    nearby = run_regression(
        ids=[t.id for t in around], out_dir=scratch.base / "around-off", root=ROOT, env={**scratch.env, "DEMO_SHOP_BUGS": "off"}, log=quiet
    )
    assert nearby.summary.failed == 0, [t.error for t in nearby.tests if t.outcome == "failed"]
    assert nearby.summary.passed >= len(around) - 2

    # the history knows each bug is now fixed
    assert {b["last_regression_outcome"] for b in Store(scratch.env["EXPLORATEST_DB"]).bugs()} == {"passed"}

    # finding the same bugs again adds nothing: each bug has exactly one test
    again = harvest_run_dir(out, ROOT, scratch.env)
    assert (again.created, again.existing) == (0, 6)


def test_reports_nothing_on_the_fixed_shop(scratch: SimpleNamespace) -> None:
    env = {**scratch.env, "DEMO_SHOP_BUGS": "off"}
    result = run_exploration(
        target="demo-shop", mode="full", decider="heuristic", seed=5, out_dir=scratch.base / "run-off", root=ROOT, env=env, log=quiet
    )
    assert [f.title for f in result.findings] == []


class ScriptedOpenAI:
    """
    A stand-in for the OpenAI client that plays all three AI stages of the loop like a model would:
    analyse (name an opportunity), generate (visit Cart, then About, then stop) and evaluate (judge the Cart page wrong).
    """

    def __init__(self) -> None:
        self.calls = {"analyse": 0, "generate": 0, "evaluate": 0}
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs: Any) -> Any:
        system, prompt = kwargs["messages"][0]["content"], kwargs["messages"][1]["content"]
        if system.startswith(ANALYSE_PROMPT):  # what earlier runs learnt can follow
            self.calls["analyse"] += 1
            reply: dict = {"opportunity": "Check every page in the main navigation renders without errors"}
        elif system == EVALUATE_PROMPT:
            self.calls["evaluate"] += 1
            on_cart = "AFTER: http" in prompt and prompt.split("AFTER: ")[1].split(" ")[0].endswith("/cart")
            reply = {"verdict": "as-expected", "actual": "The page opened", "reason": "fine", "bug": None}
            if on_cart:
                reply = {
                    "verdict": "unexpected",
                    "actual": "The empty cart gives no way back to the products",
                    "reason": "An empty cart should offer a link to keep shopping",
                    "bug": {
                        "title": "Empty cart has no continue-shopping link",
                        "severity": "sev-low",
                        "detail": "Open the cart with nothing in it.",
                    },
                }
        else:
            assert system.startswith(SYSTEM_PROMPT)
            self.calls["generate"] += 1
            path = urlsplit(prompt.split("CURRENT PAGE: ")[1].split(" ")[0]).path
            wanted = {"/": '"Cart"', "/cart": '"About"'}.get(path)
            if wanted:
                ref = next(line.split("]")[0][1:] for line in prompt.splitlines() if line.startswith("[") and f"link {wanted}" in line)
                reply = {
                    "type": "click",
                    "ref": int(ref),
                    "reason": f"{wanted} not explored yet",
                    "expected": "The page opens without errors",
                }
            else:
                reply = {"type": "done", "reason": "seen enough"}
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(reply)))])


def test_the_ai_runs_the_whole_testing_loop(scratch: SimpleNamespace) -> None:
    client = ScriptedOpenAI()
    env = {**scratch.env, "DEMO_SHOP_BUGS": "on", "OPENAI_API_KEY": "test-key-not-used", "EXPLORATEST_MODEL": "test-model"}
    out = scratch.base / "run-llm"
    result = run_exploration(
        target="demo-shop",
        mode="short",
        charters=["landmark-navigation"],
        decider="llm",
        out_dir=out,
        root=ROOT,
        env=env,
        log=quiet,
        harvest=True,
        client=client,
    )
    assert result.decider == "llm"
    assert client.calls == {"analyse": 3, "generate": 3, "evaluate": 2}  # two steps, then the agent stops
    session = result.sessions[0]
    assert session.status == "stopped-by-agent" and session.stop_reason.startswith("The agent decided it was done")
    cart, about = session.steps
    assert cart.opportunity == "Check every page in the main navigation renders without errors"
    assert cart.action.expected == "The page opens without errors"
    assert cart.evaluation is not None and (cart.evaluation.verdict, cart.evaluation.by) == ("unexpected", "ai")
    # B3 on About is a deterministic finding; the AI's judgement of the Cart page is a finding for review
    by_oracle = {f.oracle: f for f in result.findings}
    assert sorted(by_oracle) == ["ai-judge", "page-errors"]
    ai = by_oracle["ai-judge"]
    assert not ai.deterministic and ai.title == "Empty cart has no continue-shopping link" and ai.screenshot
    assert about.evaluation is not None and about.evaluation.verdict == "as-expected"
    # only deterministic bugs become regression tests: an AI judgement needs a human first
    assert [t.fingerprint for t in result.regression_tests] == [by_oracle["page-errors"].fingerprint]
    log = (out / session.log).read_text(encoding="utf-8")
    for stage in ("analyse", "generate", "execute", "evaluate", "record", "stop"):
        assert f" {stage} " in log


def test_a_session_stops_when_its_time_budget_is_used(scratch: SimpleNamespace) -> None:
    from playwright.sync_api import sync_playwright

    from exploratest.browser import launch_browser
    from exploratest.config import load_catalog, load_profile, plan_charters, resolve_inputs
    from exploratest.deciders import HeuristicDecider
    from exploratest.demo_shop import start_demo_shop
    from exploratest.session import run_session

    shop = start_demo_shop(bugs=False)
    ticks = iter([0.0, 0.0, 1e9])  # start, then after step 1 still in time, after step 2 far past the budget
    try:
        profile = load_profile("demo-shop", ROOT, {"EXPLORATEST_BASE_URL": shop.url})
        catalog, inputs = load_catalog(ROOT)
        charter = next(c for c in plan_charters(catalog, profile, "short", ["landmark-navigation"]))
        with sync_playwright() as pw:
            browser = launch_browser(pw)
            try:
                session = run_session(
                    browser=browser,
                    profile=profile,
                    charter=charter,
                    decider=HeuristicDecider(1),
                    inputs=resolve_inputs(charter, inputs, profile),
                    out_dir=scratch.base / "run-time",
                    env={},
                    clock=lambda: next(ticks),
                )
            finally:
                browser.close()
    finally:
        shop.shutdown()
        shop.server_close()
    assert session.status == "out-of-time" and len(session.steps) == 2
    assert session.stop_reason == f"Time budget used ({charter.max_minutes:g} min)."
    assert all(s.evaluation is not None and s.evaluation.by == "rules" for s in session.steps)


def test_refuses_to_overwrite_a_folder_that_is_not_an_exploratest_output(scratch: SimpleNamespace) -> None:
    out = scratch.base / "important"
    out.mkdir()
    (out / "important.txt").write_text("keep me")
    with pytest.raises(Exception, match="refusing to overwrite"):
        run_exploration(target="demo-shop", mode="short", decider="heuristic", out_dir=out, root=ROOT, env=scratch.env, log=quiet)
    assert (out / "important.txt").is_file()
