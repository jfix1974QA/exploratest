"""
One exploratory session: a LangGraph loop of five stages, repeated until a stopping condition is reached.

    analyse   AI analyses the application and identifies the next testing opportunity
    generate  AI selects an exploratory test action and states the behaviour it expects
    execute   Playwright interacts with the application
    evaluate  deterministic checks run, and AI compares the actual behaviour with the expected behaviour
    record    findings are recorded: defects, screenshots, logs and reproduction steps

Stopping conditions: the step budget or time budget is used, the agent decides it is done, a CAPTCHA appears, or
too many actions in a row cannot be done.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Literal, TypedDict
from urllib.parse import urljoin

from langgraph.graph import END, START, StateGraph
from playwright.sync_api import Browser
from playwright.sync_api import Error as PlaywrightError

from .analysis import AnalyseInput, Analyser, EvaluateInput, Evaluator, RuleAnalyser, RuleEvaluator, expected_for
from .browser_agent import authenticate, execute, host_checker, install_host_guard, observe
from .config import InputGroup, PlannedCharter, Profile
from .deciders import DecideInput, Decider
from .models import Action, Detection, Done, Finding, Model, Observation, Step, fingerprint_of
from .oracles import OracleContext, create_oracles

SessionStatus = Literal["completed", "out-of-time", "stopped-by-agent", "stuck", "blocked-captcha", "error"]
MAX_FAILED_IN_A_ROW = 5
STAGES = ("analyse", "generate", "execute", "evaluate", "record")


class SessionResult(Model):
    charter_id: str
    decider: str
    status: SessionStatus
    stop_reason: str = ""
    error: str | None = None
    steps: list[Step] = []
    findings: list[Finding] = []
    blocked_requests: list[str] = []
    duration_ms: int
    started_at_ms: int
    trace: str
    har: str
    log: str = ""
    """The session's stage-by-stage log, relative to the run folder."""


class State(TypedDict):
    observation: Observation | None
    """The page as the next analyse stage sees it (the evaluate stage's 'after' view)."""
    opportunity: str | None
    action: Action | None
    detections: list[Detection]
    """Problems found by the evaluate stage, for the record stage."""
    steps: list[Step]
    findings: list[Finding]
    steps_left: int
    failed_in_a_row: int
    status: str  # "running" or a SessionStatus
    stop_reason: str


def run_session(
    *,
    browser: Browser,
    profile: Profile,
    charter: PlannedCharter,
    decider: Decider,
    inputs: list[InputGroup],
    out_dir: Path,
    env: Mapping[str, str],
    persona: str | None = None,
    log: Callable[[str], None] = lambda _: None,
    analyser: Analyser | None = None,
    evaluator: Evaluator | None = None,
    clock: Callable[[], float] = time.monotonic,
) -> SessionResult:
    analyser = analyser or RuleAnalyser()
    evaluator = evaluator or RuleEvaluator()
    started, t0 = time.time(), clock()
    deadline = t0 + charter.max_minutes * 60
    session_dir = out_dir / "sessions" / charter.id
    (session_dir / "screenshots").mkdir(parents=True, exist_ok=True)
    trace_path, har_path, log_path = session_dir / "trace.zip", session_dir / "network.har", session_dir / "session.log"
    log_file = log_path.open("w", encoding="utf-8")

    def rel(p: Path) -> str:
        return p.relative_to(out_dir).as_posix()

    def note(step: int, stage: str, text: str) -> None:
        log_file.write(f"[{time.time() - started:7.1f}s] step {step:>3} {stage:<8} {text}\n")
        log_file.flush()

    is_allowed = host_checker(profile.allowed_hosts)
    blocked: list[str] = []
    context = browser.new_context(record_har_path=str(har_path), record_har_content="omit")
    install_host_guard(context, is_allowed, blocked)
    context.tracing.start(screenshots=True, snapshots=True, sources=False)
    page = context.new_page()
    ctx = OracleContext(page=page, is_allowed_host=is_allowed)
    oracles = create_oracles(charter.oracles)
    for o in oracles:
        o.attach(ctx)
    seen: set[str] = set()

    def new_detections() -> list[Detection]:
        out = []
        for o in oracles:
            for d in o.check(ctx):
                if fingerprint_of(d) not in seen:
                    seen.add(fingerprint_of(d))
                    out.append(d)
        return out

    def record(detections: list[Detection], steps: list[Step]) -> list[Finding]:
        out = []
        for d in detections:
            fp = fingerprint_of(d)
            seen.add(fp)
            shot = session_dir / "screenshots" / f"{fp}.png"
            try:
                page.screenshot(path=str(shot), full_page=True)
            except PlaywrightError:
                pass
            out.append(
                Finding(
                    **d.model_dump(), fingerprint=fp, charter_id=charter.id, steps=list(steps), screenshot=rel(shot), trace=rel(trace_path)
                )
            )
            kind = "" if d.deterministic else " (AI judgement: needs review)"
            log(f"  🐞 {d.severity} {d.title}{kind}")
            note(len(steps), "record", f"defect {fp} {d.severity} {d.title}{kind}; screenshot {rel(shot)}")
        return out

    def stop(status: SessionStatus, reason: str, step: int) -> dict:
        note(step, "stop", reason)
        return {"status": status, "stop_reason": reason}

    # ── the five stages ──

    def analyse_node(s: State) -> dict:
        n = len(s["steps"]) + 1
        obs = s["observation"] or observe(page)
        if obs.status == "blocked-captcha":
            return {"observation": obs, **stop("blocked-captcha", "A CAPTCHA appeared; testing never bypasses bot protection.", n)}
        opportunity = analyser.analyse(
            AnalyseInput(
                charter=charter, observation=obs, history=s["steps"], steps_left=s["steps_left"], findings=s["findings"], persona=persona
            )
        )
        if opportunity != s["opportunity"]:
            log(f"  🔎 {opportunity}")
        note(n, "analyse", f"{obs.url} — {opportunity}")
        return {"observation": obs, "opportunity": opportunity}

    def generate_node(s: State) -> dict:
        assert s["observation"] is not None
        n = len(s["steps"]) + 1
        action = decider.decide(
            DecideInput(
                charter=charter,
                observation=s["observation"],
                history=s["steps"],
                inputs=inputs,
                steps_left=s["steps_left"],
                findings=s["findings"],
                persona=persona,
                opportunity=s["opportunity"],
            )
        )
        if isinstance(action, Done):
            return {"action": action, **stop("stopped-by-agent", f"The agent decided it was done: {action.reason}", n)}
        if not action.expected:
            action = action.model_copy(update={"expected": expected_for(action, s["observation"])})
        note(n, "generate", f"{action.type}: {action.reason} — expected: {action.expected}")
        return {"action": action}

    def execute_node(s: State) -> dict:
        assert s["action"] is not None and s["observation"] is not None
        step = execute(page, s["action"], s["observation"], len(s["steps"]) + 1)
        step = step.model_copy(update={"opportunity": s["opportunity"]})
        log(f"  {step.index}. {'✓' if step.ok else '✗'} {step.code}{'' if step.ok else f' ({step.error})'}")
        note(step.index, "execute", f"{'ok' if step.ok else 'FAILED'} {step.code}{'' if step.ok else f' ({step.error})'}")
        return {
            "steps": [*s["steps"], step],
            "steps_left": s["steps_left"] - 1,
            "failed_in_a_row": 0 if step.ok else s["failed_in_a_row"] + 1,
        }

    def evaluate_node(s: State) -> dict:
        assert s["observation"] is not None
        before, step = s["observation"], s["steps"][-1]
        detections = new_detections()  # the checks wait for the page to settle, so observe after them
        after = observe(page)
        evaluation, ai_bug = evaluator.evaluate(
            EvaluateInput(charter=charter, step=step, before=before, after=after, detections=detections)
        )
        if ai_bug is not None and fingerprint_of(ai_bug) not in seen:
            detections.append(ai_bug)
        step = step.model_copy(update={"evaluation": evaluation})
        if evaluation.verdict != "as-expected":
            log(f"     ↳ {evaluation.verdict}: {evaluation.actual}")
        note(step.index, "evaluate", f"{evaluation.verdict} ({evaluation.by}): {evaluation.actual} — {evaluation.reason}")
        return {"steps": [*s["steps"][:-1], step], "observation": after, "detections": detections}

    def record_node(s: State) -> dict:
        n = len(s["steps"])
        update: dict = {"findings": [*s["findings"], *record(s["detections"], s["steps"])], "detections": []}
        if s["steps_left"] <= 0:
            update |= stop("completed", f"Step budget used ({charter.max_steps} steps).", n)
        elif clock() >= deadline:
            update |= stop("out-of-time", f"Time budget used ({charter.max_minutes:g} min).", n)
        elif s["failed_in_a_row"] >= MAX_FAILED_IN_A_ROW:
            update |= stop("stuck", f"{MAX_FAILED_IN_A_ROW} actions in a row could not be done.", n)
        return update

    def while_running(next_node: str) -> Callable[[State], str]:
        return lambda s: next_node if s["status"] == "running" else END

    graph = StateGraph(State)
    graph.add_node("analyse", analyse_node)  # type: ignore[call-overload]
    graph.add_node("generate", generate_node)  # type: ignore[call-overload]
    graph.add_node("execute", execute_node)  # type: ignore[call-overload]
    graph.add_node("evaluate", evaluate_node)  # type: ignore[call-overload]
    graph.add_node("record", record_node)  # type: ignore[call-overload]
    graph.add_edge(START, "analyse")
    graph.add_conditional_edges("analyse", while_running("generate"), ["generate", END])
    graph.add_conditional_edges("generate", while_running("execute"), ["execute", END])
    graph.add_edge("execute", "evaluate")
    graph.add_edge("evaluate", "record")
    graph.add_conditional_edges("record", while_running("analyse"), ["analyse", END])
    app = graph.compile()

    final: dict = {"steps": [], "findings": [], "status": "running", "stop_reason": ""}
    error: str | None = None
    try:
        authenticate(page, profile, env)
        page.goto(urljoin(profile.base_url, charter.start_paths[0] if charter.start_paths else profile.start_path))
        note(0, "start", f"{charter.id} on {page.url}; budget {charter.max_steps} steps, {charter.max_minutes:g} min")
        initial: State = {
            "observation": None,
            "opportunity": None,
            "action": None,
            "detections": [],
            "steps": [],
            "findings": record(new_detections(), []),  # problems on the start page, before any step
            "steps_left": charter.max_steps,
            "failed_in_a_row": 0,
            "status": "running",
            "stop_reason": "",
        }
        final = app.invoke(initial, {"recursion_limit": charter.max_steps * len(STAGES) + 10})
    except Exception as err:  # noqa: BLE001 - a session error is recorded, and the run goes on with the next charter
        error = str(err).split("\n")[0]
        log(f"  ⚠️ session error: {error}")
        note(len(final["steps"]), "error", error)
    finally:
        try:
            context.tracing.stop(path=str(trace_path))
        except PlaywrightError:
            pass
        context.close()
        log_file.close()

    status: SessionStatus = "error" if error else "completed" if final["status"] == "running" else final["status"]
    return SessionResult(
        charter_id=charter.id,
        decider=decider.name,
        status=status,
        stop_reason=error or final["stop_reason"],
        error=error,
        steps=final["steps"],
        findings=final["findings"],
        blocked_requests=blocked,
        duration_ms=int((time.time() - started) * 1000),
        started_at_ms=int(started * 1000),
        trace=rel(trace_path),
        har=rel(har_path),
        log=rel(log_path),
    )
