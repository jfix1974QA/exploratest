"""
Benchmark: the full agent (heuristic decider, fixed seed) against the Demo Shop. With planted bugs it must find
all five, and every bug must become a regression test that fails while the bug is there and passes once fixed.
"""

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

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
    assert result.summary.model_dump() == {"charters": 6, "findings": 6, "confirmed": 6, "tests_generated": 6}

    # Allure: one result per charter session, failed when it found bugs
    results = [json.loads(p.read_text(encoding="utf-8")) for p in (out / "allure-results").glob("*-result.json")]
    assert len(results) == 6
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
    tests = list_regression_tests(ROOT, scratch.env)
    assert len(tests) == 6
    assert all("bug" in t.tags and "demo-shop" in t.tags for t in tests)
    ids = [t.id for t in tests]

    buggy = run_regression(ids=ids, out_dir=scratch.base / "reg-on", root=ROOT, env={**scratch.env, "DEMO_SHOP_BUGS": "on"}, log=quiet)
    assert (buggy.summary.total, buggy.summary.failed, buggy.summary.passed) == (6, 6, 0)
    for t in buggy.tests:
        assert t.error and "is still present" in t.error, t.title

    fixed = run_regression(ids=ids, out_dir=scratch.base / "reg-off", root=ROOT, env={**scratch.env, "DEMO_SHOP_BUGS": "off"}, log=quiet)
    assert (fixed.summary.total, fixed.summary.passed, fixed.summary.failed) == (6, 6, 0)
    assert list((scratch.base / "reg-off" / "allure-results").glob("*-result.json")), "allure-pytest writes results"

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
    """A stand-in for the OpenAI client that explores like a model would: visit About, then stop."""

    def __init__(self) -> None:
        self.calls = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs: Any) -> Any:
        self.calls += 1
        prompt = kwargs["messages"][1]["content"]
        if "CURRENT PAGE: http" in prompt and "/about" not in prompt.split("CURRENT PAGE: ")[1].split(" ")[0]:
            ref = next(line.split("]")[0][1:] for line in prompt.splitlines() if line.startswith("[") and '"About"' in line)
            reply = {"type": "click", "ref": int(ref), "reason": "the About page has not been explored"}
        else:
            reply = {"type": "done", "reason": "seen enough"}
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(reply)))])


def test_the_openai_decider_drives_the_browser(scratch: SimpleNamespace) -> None:
    client = ScriptedOpenAI()
    env = {**scratch.env, "DEMO_SHOP_BUGS": "on", "OPENAI_API_KEY": "test-key-not-used", "EXPLORATEST_MODEL": "test-model"}
    result = run_exploration(
        target="demo-shop",
        mode="short",
        charters=["landmark-navigation"],
        decider="llm",
        out_dir=scratch.base / "run-llm",
        root=ROOT,
        env=env,
        log=quiet,
        harvest=False,
        client=client,
    )
    assert result.decider == "llm" and client.calls == 2
    assert result.sessions[0].status == "stopped-by-agent"
    assert [f.oracle for f in result.findings] == ["page-errors"]  # B3, on the About page the model chose to visit


def test_refuses_to_overwrite_a_folder_that_is_not_an_exploratest_output(scratch: SimpleNamespace) -> None:
    out = scratch.base / "important"
    out.mkdir()
    (out / "important.txt").write_text("keep me")
    with pytest.raises(Exception, match="refusing to overwrite"):
        run_exploration(target="demo-shop", mode="short", decider="heuristic", out_dir=out, root=ROOT, env=scratch.env, log=quiet)
    assert (out / "important.txt").is_file()
