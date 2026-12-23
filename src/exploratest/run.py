"""An exploration run: plan charters, run a session for each, merge findings, turn each bug into a regression test."""

from __future__ import annotations

import os
import secrets
import shutil
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from playwright.sync_api import sync_playwright

from .allure_results import write_session_result
from .analysis import Analyser, Evaluator, LlmAnalyser, LlmEvaluator, RuleAnalyser, RuleEvaluator, ask_openai
from .browser import launch_browser
from .claude_engine import KEY as CLAUDE_KEY
from .claude_engine import ClaudeEngine, ask_claude, connect, pack_tests_for, read_reply
from .config import AiSettings, ConfigError, Mode, load_catalog, load_profile, plan_charters, resolve_inputs
from .deciders import Decider, HeuristicDecider, LlmDecider, hash_seed
from .harvest import HarvestedTest, harvest_findings
from .learning import Memory
from .models import SEVERITY_ORDER, Finding, Model, Step
from .planner import Ask, PlannedApproach, by_person, by_priority, choose_next
from .session import SessionResult, run_session
from .store import Store, db_path, now
from .testpack import read_test_pack

DeciderChoice = Literal["auto", "heuristic", "llm", "claude"]
"""claude: use Claude on a target that does not normally use it. It is never chosen automatically, as each run is charged."""
Log = Callable[[str], None]


class RunSummary(Model):
    charters: int
    findings: int
    confirmed: int
    tests_generated: int
    around_tests: int = 0
    """Tests added around the bugs: what the bugs, or their fixes, may affect."""


class SessionSummary(Model):
    charter_id: str
    decider: str
    status: str
    stop_reason: str = ""
    error: str | None = None
    steps: list[Step] = []
    blocked_requests: list[str] = []
    duration_ms: int
    trace: str
    har: str
    log: str = ""


class RunResult(Model):
    id: str
    target: str
    mode: Mode
    decider: str
    seed: int
    started_at: str
    finished_at: str
    summary: RunSummary
    findings: list[Finding]
    regression_tests: list[HarvestedTest]
    """The regression test for each bug: newly generated, or already in the pack."""
    sessions: list[SessionSummary]
    plan: list[PlannedApproach] = []
    """The approaches in the order they ran, who chose each, and why."""


def new_run_id(at: datetime | None = None) -> str:
    return (at or datetime.now()).strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(2)


def prepare_out_dir(out_dir: Path) -> None:
    """Refuses to wipe a folder that is not an earlier Exploratest output."""
    if out_dir.exists():
        entries = [p.name for p in out_dir.iterdir()]
        if entries and "run.json" not in entries:
            raise ConfigError(f"Output folder {out_dir} is not empty and is not an Exploratest output folder; refusing to overwrite it")
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)


@dataclass
class LoopAi:
    """The AI behind the loop's analyse, generate and evaluate stages, or their offline rules when there is no AI."""

    analyser: Analyser
    decider: Decider
    evaluator: Evaluator


def _openai(choice: DeciderChoice, env: Mapping[str, str], client: Any) -> tuple[Any, str] | None:
    use_llm = choice == "llm" or (choice == "auto" and bool(env.get("OPENAI_API_KEY")))
    if not use_llm:
        return None
    if client is None:
        if not env.get("OPENAI_API_KEY"):
            raise ConfigError("--decider llm needs OPENAI_API_KEY")
        from openai import OpenAI

        client = OpenAI(api_key=env["OPENAI_API_KEY"])
    model = env.get("EXPLORATEST_MODEL")
    if not model:
        raise ConfigError("Set EXPLORATEST_MODEL to the OpenAI model to use for exploration")
    return client, model


def make_decider(choice: DeciderChoice, seed: int, env: Mapping[str, str], log: Log, client: Any = None) -> Decider:
    return make_loop_ai(choice, seed, env, log, client).decider


def make_loop_ai(choice: DeciderChoice, seed: int, env: Mapping[str, str], log: Log, client: Any = None, memory: str = "") -> LoopAi:
    heuristic, rules_analyser, rules_evaluator = HeuristicDecider(seed), RuleAnalyser(), RuleEvaluator()
    ai = _openai(choice, env, client)
    if ai is None:
        return LoopAi(rules_analyser, heuristic, rules_evaluator)
    client, model = ai

    def fallback(stage: str) -> Callable[[str], None]:
        return lambda reason: log(f"  ↪ LLM reply unusable ({reason}); {stage} by rules for this step")

    return LoopAi(
        LlmAnalyser(client, model, rules_analyser, fallback("analysis"), memory),
        LlmDecider(client, model, heuristic, lambda r: log(f"  ↪ LLM reply unusable ({r}); heuristic step used"), memory),
        LlmEvaluator(client, model, rules_evaluator, fallback("evaluation")),
    )


def run_exploration(
    *,
    target: str,
    mode: Mode = "short",
    charters: list[str] | None = None,
    decider: DeciderChoice = "auto",
    seed: int = 1,
    out_dir: Path | str = "exploratest-out",
    run_id: str | None = None,
    headed: bool = False,
    root: Path | str = ".",
    env: Mapping[str, str] | None = None,
    log: Log = print,
    harvest: bool = True,
    client: Any = None,
) -> RunResult:
    root = Path(root).resolve()
    env = dict(os.environ if env is None else env)
    out = (root / out_dir).resolve()

    # The built-in practice target starts itself unless EXPLORATEST_BASE_URL points somewhere else.
    shop = None
    if target == "demo-shop" and not env.get("EXPLORATEST_BASE_URL"):
        from .demo_shop import start_demo_shop

        shop = start_demo_shop(bugs=env.get("DEMO_SHOP_BUGS") != "off")
        env["EXPLORATEST_BASE_URL"] = shop.url
        log(f"Started the local Demo Shop at {shop.url}")
    try:
        return _explore(target, mode, charters, decider, seed, out, run_id or new_run_id(), headed, root, env, log, harvest, client)
    finally:
        if shop:
            shop.shutdown()
            shop.server_close()


def _explore(
    target: str,
    mode: Mode,
    only: list[str] | None,
    decider_choice: DeciderChoice,
    seed: int,
    out: Path,
    run_id: str,
    headed: bool,
    root: Path,
    env: dict[str, str],
    log: Log,
    harvest: bool,
    client: Any,
) -> RunResult:
    profile = load_profile(target, root, env)
    catalog, inputs = load_catalog(root)
    plan = plan_charters(catalog, profile, mode, only)
    limit = len(plan)  # sessions in this run
    if only:
        unknown = [c for c in only if not any(p.id == c for p in plan)]
        if unknown:
            raise ConfigError(f"Charter(s) not available for target {target}: {', '.join(unknown)}")
    prepare_out_dir(out)
    started_at = now()
    log(f"Exploratest: {len(plan)} charter(s) against {profile.name} ({profile.base_url}), mode {mode}")

    claude, pack = None, []
    ai_settings = profile.ai or (AiSettings(provider="claude") if decider_choice == "claude" else None)
    if ai_settings:  # this target reasons with Claude or the offline rules, never the default AI
        if decider_choice in ("llm", "claude") or (decider_choice == "auto" and env.get(CLAUDE_KEY)):
            claude = client or connect(ai_settings, env)
            pack = read_test_pack(root, target, catalog)
            log(f"Claude ({ai_settings.model}) plans and judges each step")
        else:
            why = f"no {CLAUDE_KEY}" if decider_choice == "auto" else "chosen for this run"
            log(f"The offline rules choose the steps ({why})")
        decider_choice = "heuristic"

    # An AI plans the run, and learns from earlier ones. The offline rules do neither, so their runs can be repeated exactly.
    store = Store(db_path(root, env))
    openai = None if ai_settings else _openai(decider_choice, env, client)
    memory = store.memory(target) if claude is not None or openai else Memory()
    ask: Ask | None = None
    if claude is not None and ai_settings:
        engine_settings = ai_settings
        ask = lambda system, prompt, schema: read_reply(ask_claude(claude, engine_settings, system, prompt, schema))  # noqa: E731
    elif openai:
        ask = lambda system, prompt, _: ask_openai(*openai, system, prompt)  # noqa: E731
    left = plan_charters(catalog, profile, mode, every=True) if ask and not only else list(plan)
    chosen: list[PlannedApproach] = []
    if memory:
        log(f"Learnt from earlier runs: {len(memory.approaches)} approach(es) run before, {len(memory.problems)} known problem(s)")

    sessions: list[SessionResult] = []
    decider_name = "heuristic"
    with sync_playwright() as pw:
        browser = launch_browser(pw, headless=not headed)
        try:
            while left and len(chosen) < limit:
                if only:
                    charter, choice = left[0], by_person(left[0])
                elif ask and len(left) > 1:
                    charter, choice = choose_next(ask, profile.name, left, chosen, limit - len(chosen), memory, log)
                else:
                    charter, choice = left[0], by_priority(left[0])
                left = [c for c in left if c.id != charter.id]
                chosen.append(choice)
                if choice.by == "ai":
                    log(f"\n🗺️ Session {len(chosen)} of {limit}: the AI chose {charter.title}. {choice.reason}")
                learnt = memory.for_session(charter.id) if ask else ""
                ai = make_loop_ai(decider_choice, hash_seed(seed, charter.id), env, log, client, learnt)
                charter_inputs = resolve_inputs(charter, inputs, profile)
                engine: ClaudeEngine | None = None
                if claude is not None and ai_settings:
                    tests = pack_tests_for(pack, charter.id)
                    engine = ClaudeEngine(
                        claude, ai_settings, charter, ai.decider,
                        inputs=charter_inputs, rules=profile.business_rules, tests=tests, memory=learnt, log=log,
                    )  # fmt: skip
                    ai = LoopAi(engine, engine, engine)
                decider = ai.decider
                decider_name = decider.name
                persona = profile.personas[hash_seed(seed, charter.id, "persona") % len(profile.personas)] if profile.personas else None
                m = charter.mission
                log(
                    f"\n🧭 {charter.id}: Explore {m.explore} with {m.with_} to discover {m.discover} [{decider.name}{f', {persona}' if persona else ''}]"
                )
                session = run_session(
                    browser=browser,
                    profile=profile,
                    charter=charter,
                    decider=decider,
                    inputs=charter_inputs,
                    out_dir=out,
                    env=env,
                    persona=persona,
                    log=log,
                    analyser=ai.analyser,
                    evaluator=ai.evaluator,
                )
                (out / "sessions" / charter.id / "session.json").write_text(
                    session.model_dump_json(by_alias=True, indent=2), encoding="utf-8"
                )
                write_session_result(out / "allure-results", out, target, charter, session, persona)
                log(f"  → {session.status}: {session.stop_reason} {len(session.steps)} steps, {len(session.findings)} finding(s)")
                if engine:
                    log(f"  → {engine.usage()}")
                sessions.append(session)
                if ask:
                    memory.add_session(session, now())
        finally:
            browser.close()

    # Merge findings across sessions by fingerprint.
    by_fp: dict[str, Finding] = {}
    for f in (f for s in sessions for f in s.findings):
        if f.fingerprint in by_fp:
            by_fp[f.fingerprint].occurrences += 1
        else:
            by_fp[f.fingerprint] = f.model_copy(deep=True)
    findings = sorted(by_fp.values(), key=lambda f: (SEVERITY_ORDER[f.severity], f.title))
    harvested = harvest_findings(findings=findings, target=target, root=root, env=env, run=run_id, log=log) if harvest else None
    result = RunResult(
        id=run_id,
        target=target,
        mode=mode,
        decider=decider_name,
        seed=seed,
        started_at=started_at,
        finished_at=now(),
        summary=RunSummary(
            charters=len(sessions),
            findings=len(findings),
            confirmed=sum(1 for f in findings if f.deterministic),
            tests_generated=harvested.created if harvested else 0,
            around_tests=harvested.around_created if harvested else 0,
        ),
        findings=findings,
        regression_tests=harvested.tests if harvested else [],
        sessions=[SessionSummary.model_validate(s.model_dump(exclude={"findings"})) for s in sessions],
        plan=chosen,
    )
    (out / "findings.json").write_text(_json([f.to_json() for f in findings]), encoding="utf-8")
    (out / "summary.json").write_text(_json(result.summary.to_json()), encoding="utf-8")
    (out / "run.json").write_text(result.model_dump_json(by_alias=True, indent=2, exclude_none=True), encoding="utf-8")
    store.record_exploration(run_id, result, out)
    return result


def _json(data: Any) -> str:
    import json

    return json.dumps(data, indent=2, ensure_ascii=False)
