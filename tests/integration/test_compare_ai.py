"""The comparison of Claude with the offline rules, with a scripted Claude: no request leaves the computer."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def compare() -> Any:
    spec = importlib.util.spec_from_file_location("compare_ai", ROOT / "scripts" / "compare_ai.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ScriptedClaude:
    """Goes to About, where a script error is planted, then to the basket again and again; judges every step as expected."""

    def __init__(self, tokens: int) -> None:
        self.tokens, self.prompts, self.systems = tokens, [], []  # type: ignore[var-annotated]
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **request: Any) -> Any:
        self.prompts.append(request["messages"][0]["content"])
        self.systems.append(request["system"][0]["text"])
        if "approach" in request["output_config"]["format"]["schema"]["properties"]:
            first = "(this is the first session)" in self.prompts[-1]
            reply: dict[str, Any] = {"approach": "newsletter-signup" if first else "cart-quantity-boundaries", "reason": "Untested."}
        elif "opportunity" in request["output_config"]["format"]["schema"]["properties"]:
            path = "/about" if "(none yet)" in self.prompts[-1] else "/cart"
            action = {"type": "goto", "ref": None, "double": None, "value": None, "path": path, "reason": "look", "expected": "It opens."}
            reply = {"opportunity": "Look around", "hypothesis": f"{path} may fail", "test_id": None, "action": action}
        else:
            reply = {"verdict": "as-expected", "actual": "It opened.", "reason": "ok", "hypothesis": "ruled-out", "pack_test": "not-tested"}
            reply["bug"] = None
        usage = SimpleNamespace(
            input_tokens=self.tokens, cache_creation_input_tokens=0, cache_read_input_tokens=0, output_tokens=0
        )  # fmt: skip
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=json.dumps(reply))], stop_reason="end_turn", usage=usage)


def env(tmp: Path) -> dict[str, str]:
    return {"DEMO_SHOP_BUGS": "on", "EXPLORATEST_DB": str(tmp / "history.db"), "EXPLORATEST_REGRESSION_DIR": str(tmp / "pack")}


def test_claude_explores_the_demo_shop_when_asked_and_is_scored(compare: Any, tmp_path: Path) -> None:
    claude = ScriptedClaude(tokens=1000)
    meter = compare.Metered(claude, limit=2.0)
    result = compare.explore("claude", 1, tmp_path / "claude", env(tmp_path), meter)
    assert result.decider == "claude"
    scored = compare.score(result)
    assert scored["found"]["B3"]["step"] == 1 and scored["steps"] == 40
    assert meter.requests == 82 and not meter.stopped and meter.usd == pytest.approx(82 * 0.004)  # 2 to plan, 2 for each step
    # it ran what the AI chose, and the second session was told what the first one found
    assert [(p.charter_id, p.by) for p in result.plan] == [("newsletter-signup", "ai"), ("cart-quantity-boundaries", "ai")]
    last_system = claude.systems[-1]
    assert "LEARNT FROM EARLIER SESSIONS" in last_system and "found in this run" in last_system
    # a shop tester, not a bank tester, and never told that there are planted bugs
    told = "\n".join([*claude.systems, *claude.prompts]).lower()
    assert "cart line quantities" in told and "bank" not in told and "planted" not in told and "demo_shop_bugs" not in told
    assert not (tmp_path / "pack").exists()  # nothing goes into a regression pack


def test_no_request_is_made_once_the_limit_is_near(compare: Any, tmp_path: Path) -> None:
    claude = ScriptedClaude(tokens=25_000)  # 10 cents a request
    meter = compare.Metered(claude, limit=1.0)
    result = compare.explore("claude", 1, tmp_path / "claude", env(tmp_path), meter)
    assert meter.stopped and meter.usd <= 1.0 and len(claude.prompts) == meter.requests
    assert any(x.hypothesis is None for s in result.sessions for x in s.steps)  # the rest was by the rules, and is counted


def test_claude_is_never_chosen_automatically_for_the_shops(compare: Any, tmp_path: Path) -> None:
    from exploratest.run import run_exploration

    result = run_exploration(
        target="demo-shop", charters=["landmark-navigation"], out_dir=tmp_path / "auto", root=ROOT, harvest=False, log=lambda _: None,
        env={**env(tmp_path), "ANTHROPIC_API_KEY": "a-key"},
    )  # fmt: skip
    assert result.decider == "heuristic"
