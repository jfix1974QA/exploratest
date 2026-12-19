"""One exploratory session: a LangGraph loop of observe → decide → act → check."""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Literal, TypedDict
from urllib.parse import urljoin

from langgraph.graph import END, START, StateGraph
from playwright.sync_api import Browser
from playwright.sync_api import Error as PlaywrightError

from .browser_agent import authenticate, execute, host_checker, install_host_guard, observe
from .config import InputGroup, PlannedCharter, Profile
from .deciders import DecideInput, Decider
from .models import Action, Done, Finding, Model, Observation, Step, fingerprint_of
from .oracles import OracleContext, create_oracles

SessionStatus = Literal["completed", "stopped-by-agent", "blocked-captcha", "error"]


class SessionResult(Model):
    charter_id: str
    decider: str
    status: SessionStatus
    error: str | None = None
    steps: list[Step] = []
    findings: list[Finding] = []
    blocked_requests: list[str] = []
    duration_ms: int
    started_at_ms: int
    trace: str
    har: str


class State(TypedDict):
    observation: Observation | None
    action: Action | None
    steps: list[Step]
    findings: list[Finding]
    steps_left: int
    status: str  # "running" or a SessionStatus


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
) -> SessionResult:
    started = time.time()
    session_dir = out_dir / "sessions" / charter.id
    (session_dir / "screenshots").mkdir(parents=True, exist_ok=True)
    trace_path, har_path = session_dir / "trace.zip", session_dir / "network.har"

    def rel(p: Path) -> str:
        return p.relative_to(out_dir).as_posix()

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

    def collect(steps: list[Step]) -> list[Finding]:
        out = []
        for o in oracles:
            for d in o.check(ctx):
                fp = fingerprint_of(d)
                if fp in seen:
                    continue
                seen.add(fp)
                shot = session_dir / "screenshots" / f"{fp}.png"
                try:
                    page.screenshot(path=str(shot), full_page=True)
                except PlaywrightError:
                    pass
                out.append(
                    Finding(
                        **d.model_dump(),
                        fingerprint=fp,
                        charter_id=charter.id,
                        steps=list(steps),
                        screenshot=rel(shot),
                        trace=rel(trace_path),
                    )
                )
                log(f"  🐞 {d.severity} {d.title}")
        return out

    def observe_node(s: State) -> dict:
        obs = observe(page)
        return {"observation": obs, "status": "blocked-captcha" if obs.status == "blocked-captcha" else s["status"]}

    def decide_node(s: State) -> dict:
        assert s["observation"] is not None
        action = decider.decide(
            DecideInput(
                charter=charter,
                observation=s["observation"],
                history=s["steps"],
                inputs=inputs,
                steps_left=s["steps_left"],
                findings=s["findings"],
                persona=persona,
            )
        )
        return {"action": action, "status": "stopped-by-agent" if isinstance(action, Done) else s["status"]}

    def act_node(s: State) -> dict:
        assert s["action"] is not None and s["observation"] is not None
        step = execute(page, s["action"], s["observation"], len(s["steps"]) + 1)
        log(f"  {step.index}. {'✓' if step.ok else '✗'} {step.code}{'' if step.ok else f' ({step.error})'}")
        return {"steps": [*s["steps"], step], "steps_left": s["steps_left"] - 1}

    def check_node(s: State) -> dict:
        found = collect(s["steps"])
        return {"findings": [*s["findings"], *found], "status": "completed" if s["steps_left"] <= 0 else s["status"]}

    def while_running(next_node: str) -> Callable[[State], str]:
        return lambda s: next_node if s["status"] == "running" else END

    graph = StateGraph(State)
    graph.add_node("observe", observe_node)  # type: ignore[call-overload]
    graph.add_node("decide", decide_node)  # type: ignore[call-overload]
    graph.add_node("act", act_node)  # type: ignore[call-overload]
    graph.add_node("check", check_node)  # type: ignore[call-overload]
    graph.add_edge(START, "observe")
    graph.add_conditional_edges("observe", while_running("decide"), ["decide", END])
    graph.add_conditional_edges("decide", while_running("act"), ["act", END])
    graph.add_edge("act", "check")
    graph.add_conditional_edges("check", while_running("observe"), ["observe", END])
    app = graph.compile()

    final: dict = {"steps": [], "findings": [], "status": "running"}
    error: str | None = None
    try:
        authenticate(page, profile, env)
        page.goto(urljoin(profile.base_url, charter.start_paths[0] if charter.start_paths else profile.start_path))
        initial: State = {
            "observation": None,
            "action": None,
            "steps": [],
            "findings": collect([]),
            "steps_left": charter.max_steps,
            "status": "running",
        }
        final = app.invoke(initial, {"recursion_limit": charter.max_steps * 4 + 10})
    except Exception as err:  # noqa: BLE001 - a session error is recorded, and the run goes on with the next charter
        error = str(err).split("\n")[0]
        log(f"  ⚠️ session error: {error}")
    finally:
        try:
            context.tracing.stop(path=str(trace_path))
        except PlaywrightError:
            pass
        context.close()

    status: SessionStatus = "error" if error else "completed" if final["status"] == "running" else final["status"]
    return SessionResult(
        charter_id=charter.id,
        decider=decider.name,
        status=status,
        error=error,
        steps=final["steps"],
        findings=final["findings"],
        blocked_requests=blocked,
        duration_ms=int((time.time() - started) * 1000),
        started_at_ms=int(started * 1000),
        trace=rel(trace_path),
        har=rel(har_path),
    )
