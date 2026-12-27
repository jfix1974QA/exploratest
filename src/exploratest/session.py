"""
One exploratory session: a LangGraph loop of five stages, repeated until a stopping condition is reached.

    analyse   observe the page and the application state; identify risks, unusual behaviour and the next testing
              opportunity, following up a lead (earlier unusual behaviour) when there is one
    generate  choose an exploratory action and state the behaviour it expects
    execute   Playwright interacts with the application; network and console activity is recorded
    evaluate  deterministic checks run, and actual behaviour is compared with the expected behaviour and the
              target's business rules; unusual behaviour becomes a lead to investigate next
    record    each problem becomes a defect candidate with reproduction steps, screenshot, logs and network evidence

Stopping conditions: the step budget or time budget is used, the agent decides it is done, a CAPTCHA appears, or
too many actions in a row cannot be done.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Literal, TypedDict
from urllib.parse import urljoin, urlsplit

from langgraph.graph import END, START, StateGraph
from playwright.sync_api import Browser
from playwright.sync_api import Error as PlaywrightError

from .analysis import AnalyseInput, Analyser, EvaluateInput, Evaluator, RuleAnalyser, RuleEvaluator, expected_for
from .browser_agent import AuthError, RequestTracker, execute, host_checker, install_host_guard, observe, path_blocker, sign_in, signed_out
from .config import InputGroup, PlannedCharter, Profile
from .deciders import DecideInput, Decider
from .investigation import (
    EvidenceRecorder,
    Lead,
    add_lead,
    lead_from,
    page_risks,
    read_state,
    state_changes,
    take_lead,
    unusual_behaviour,
    write_candidate,
)
from .ledger import LedgerOracle
from .local_reset import reset_local_data
from .models import Action, AppState, Detection, Done, Finding, Goto, Hypothesis, Model, Observation, Step, fingerprint_of
from .oracles import OracleContext, create_oracles, is_platform_noise

SessionStatus = Literal["completed", "out-of-time", "stopped-by-agent", "stuck", "blocked-captcha", "error"]
MAX_FAILED_IN_A_ROW = 5
RECOVER_AFTER = 2
"""Failed actions in a row before the page is loaded again, which clears whatever is in the way."""
MAX_RECOVERIES = 3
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
    hypothesis: Hypothesis | None
    """The suspected problem that the action tries, when the decider states one."""
    risks: list[str]
    """Risky areas on the current page."""
    lead: Lead | None
    """The lead being followed in this step."""
    leads: list[Lead]
    """Unusual behaviour still to investigate."""
    unusual: list[str]
    """Unusual behaviour seen in the last step."""
    action: Action | None
    detections: list[Detection]
    """Problems found by the evaluate stage, for the record stage."""
    steps: list[Step]
    findings: list[Finding]
    steps_left: int
    failed_in_a_row: int
    recoveries: int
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
    is_blocked = path_blocker(profile.blocked_paths)
    install_host_guard(context, is_allowed, blocked, is_blocked)
    context.tracing.start(screenshots=True, snapshots=True, sources=False)
    page = context.new_page()
    ctx = OracleContext(page=page, is_allowed_host=is_allowed)
    oracles = create_oracles(charter.oracles)
    for o in oracles:
        o.attach(ctx)
    ledger = next((o for o in oracles if isinstance(o, LedgerOracle)), None)
    requests = RequestTracker(page, is_allowed)
    evidence = EvidenceRecorder(is_allowed)
    evidence.attach(page)
    seen: set[str] = set()

    def look() -> Observation:
        """The page and the application state behind it."""
        if is_allowed(page.url) and signed_out(page, profile):  # never explore a sign-in form, or report on pages not reached
            raise AuthError(f"{profile.name} is asking to sign in again: the session ended")
        obs = observe(page, is_blocked)
        if obs.status != "ok":
            return obs
        state = read_state(page, profile.state)
        if ledger:
            state.data |= ledger.summary()
        return obs.model_copy(update={"state": state})

    def off_site(url: str) -> bool:
        return bool(urlsplit(url).hostname) and not is_allowed(url)

    def new_detections() -> list[Detection]:
        out = []
        requests.wait()
        found = [d for o in oracles for d in o.check(ctx)]
        rules = {d.rule for d in found if d.oracle == "ledger"}
        if rules & {"zero-moves-nothing", "negative-is-rejected"}:  # the same problem, with what it did to the money
            found = [d for d in found if (d.oracle, d.rule) != ("bank-math", "only-positive-amounts-move")]
        for d in found:
            if off_site(page.url) or is_platform_noise(d.oracle, d.detail):
                note(evidence.step, "ignore", f"not the target's: {d.title} (on {urlsplit(page.url).hostname})")
                continue
            if fingerprint_of(d) not in seen:
                seen.add(fingerprint_of(d))
                rule = profile.rule_for(d.oracle, d.rule)
                out.append(d.model_copy(update={"business_rule": rule.rule}) if rule and not d.business_rule else d)
        return out

    def record(detections: list[Detection], steps: list[Step], state: AppState | None) -> list[Finding]:
        out = []
        n = len(steps)
        network, console = evidence.for_step(n)
        last = steps[-1] if steps else None
        for d in detections:
            fp = fingerprint_of(d)
            seen.add(fp)
            shot = session_dir / "screenshots" / f"{fp}.png"
            try:
                page.screenshot(path=str(shot), full_page=True)
            except PlaywrightError:
                pass
            finding = Finding(
                **d.model_dump(),
                fingerprint=fp,
                charter_id=charter.id,
                steps=list(steps),
                screenshot=rel(shot),
                trace=rel(trace_path),
                expected=last.action.expected if last else "The page loads without problems.",
                actual=(last.evaluation.actual if last and last.evaluation else d.title),
                network=network,
                console=console,
                state=state,
            )
            files = {
                "Screenshot": rel(shot),
                "Playwright trace": rel(trace_path),
                "Network log (HAR)": rel(har_path),
                "Session log": rel(log_path),
            }
            finding.candidate = write_candidate(finding, profile.name, session_dir, out_dir, files)
            out.append(finding)
            kind = "" if d.deterministic else " (AI judgement: needs review)"
            log(f"  🐞 {d.severity} {d.title}{kind}")
            rule = f"; breaks: {d.business_rule.rstrip('.')}" if d.business_rule else ""
            note(n, "record", f"defect candidate {fp} {d.severity} {d.title}{kind}{rule}; {finding.candidate}")
        return out

    def stop(status: SessionStatus, reason: str, step: int) -> dict:
        note(step, "stop", reason)
        return {"status": status, "stop_reason": reason}

    # ── the five stages ──

    def analyse_node(s: State) -> dict:
        n = len(s["steps"]) + 1
        obs = s["observation"] or look()
        if obs.status == "blocked-captcha" and not off_site(obs.url):  # one on another site is left alone: the next step leaves it
            return {"observation": obs, **stop("blocked-captcha", "A CAPTCHA appeared; testing never bypasses bot protection.", n)}
        risks = page_risks(obs)
        lead, leads = take_lead(s["leads"], obs)
        opportunity = analyser.analyse(
            AnalyseInput(
                charter=charter,
                observation=obs,
                history=s["steps"],
                steps_left=s["steps_left"],
                findings=s["findings"],
                persona=persona,
                risks=risks,
                unusual=s["unusual"],
                lead=lead,
            )
        )
        if opportunity != s["opportunity"]:
            log(f"  🔎 {opportunity}")
        if n == 1 and obs.state and obs.state.data:  # later changes are logged by the evaluate stage
            note(n, "observe", "state: " + "; ".join(f"{k}: {v}" for k, v in obs.state.data.items()))
        if risks and risks != s["risks"]:
            note(n, "risks", "; ".join(risks))
        note(n, "analyse", f"{obs.url} — {opportunity}")
        return {"observation": obs, "opportunity": opportunity, "risks": risks, "lead": lead, "leads": leads}

    def generate_node(s: State) -> dict:
        assert s["observation"] is not None
        n = len(s["steps"]) + 1
        url = s["observation"].url
        start = charter.start_paths[0] if charter.start_paths else profile.start_path
        recovery: Goto | None = None
        if off_site(url):
            recovery = Goto(path=start, reason=f"a link led to {urlsplit(url).hostname}, outside the target: return to it")
        elif s["failed_in_a_row"] >= RECOVER_AFTER and s["recoveries"] < MAX_RECOVERIES:
            here = urlsplit(url)
            path = "/" + here.path.lstrip("/") + (f"?{here.query}" if here.query else "")
            recovery = Goto(path=path, reason="actions are being blocked: load the page again to clear what is in the way")
        if recovery:
            recovery = recovery.model_copy(update={"expected": expected_for(recovery, s["observation"])})
            note(n, "recover", f"{recovery.path}: {recovery.reason}")
            blocked_here = 0 if off_site(url) else 1
            return {"action": recovery, "hypothesis": None, "recoveries": s["recoveries"] + blocked_here}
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
                focus=s["lead"].field if s["lead"] else None,
            )
        )
        if isinstance(action, Done):
            return {"action": action, **stop("stopped-by-agent", f"The agent decided it was done: {action.reason}", n)}
        if not action.expected:
            action = action.model_copy(update={"expected": expected_for(action, s["observation"])})
        hypothesis: Hypothesis | None = getattr(decider, "hypothesis", None)
        if hypothesis:
            pack = f" [{hypothesis.test_id}]" if hypothesis.test_id else ""
            if hypothesis != s["hypothesis"]:
                log(f"  💡 Hypothesis{pack}: {hypothesis.statement}")
            note(n, "suppose", f"{hypothesis.statement}{pack}")
        note(n, "generate", f"{action.type}: {action.reason} — expected: {action.expected}")
        return {"action": action, "hypothesis": hypothesis}

    def execute_node(s: State) -> dict:
        assert s["action"] is not None and s["observation"] is not None
        evidence.step = len(s["steps"]) + 1  # network and console activity from now on belongs to this step
        step = execute(page, s["action"], s["observation"], evidence.step, profile.base_url)
        step = step.model_copy(update={"opportunity": s["opportunity"], "hypothesis": s["hypothesis"], "risks": s["risks"]})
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
        after = look()
        signals = evidence.signals(step.index)
        changes = state_changes(before.state, after.state)
        evaluation, ai_bug = evaluator.evaluate(
            EvaluateInput(
                charter=charter,
                step=step,
                before=before,
                after=after,
                detections=detections,
                signals=signals,
                changes=changes,
                business_rules=profile.business_rules,
            )
        )
        if ai_bug is not None and fingerprint_of(ai_bug) not in seen:
            detections.append(ai_bug)
        unusual = unusual_behaviour(step, evaluation, signals, changes, reported=bool(detections))
        step = step.model_copy(update={"evaluation": evaluation, "signals": unusual})
        steps = [*s["steps"][:-1], step]
        leads = add_lead(s["leads"], lead_from(step, steps, unusual))
        if evaluation.verdict != "as-expected":
            log(f"     ↳ {evaluation.verdict}: {evaluation.actual}")
        if evaluation.hypothesis in ("confirmed", "ruled-out"):
            log(f"     ↳ hypothesis {evaluation.hypothesis.replace('-', ' ')}: {evaluation.actual}")
        note(step.index, "evaluate", f"{evaluation.verdict} ({evaluation.by}): {evaluation.actual} — {evaluation.reason}")
        if changes:
            note(step.index, "state", "; ".join(changes))
        if unusual:
            note(step.index, "unusual", "; ".join(unusual) + (f" → lead: investigate {leads[-1].field or leads[-1].path}" if leads else ""))
        return {"steps": steps, "observation": after, "detections": detections, "unusual": unusual, "leads": leads}

    def record_node(s: State) -> dict:
        n = len(s["steps"])
        state = s["observation"].state if s["observation"] else None
        update: dict = {"findings": [*s["findings"], *record(s["detections"], s["steps"], state)], "detections": []}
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
        if reset_local_data(profile, env):
            note(0, "reset", "the local copy's sample data was put back")
        sign_in(context, profile, env)
        page.goto(urljoin(profile.base_url, charter.start_paths[0] if charter.start_paths else profile.start_path))
        note(0, "start", f"{charter.id} on {page.url}; budget {charter.max_steps} steps, {charter.max_minutes:g} min")
        start = look()
        initial: State = {
            "observation": start,
            "opportunity": None,
            "hypothesis": None,
            "risks": [],
            "lead": None,
            "leads": [],
            "unusual": [],
            "action": None,
            "detections": [],
            "steps": [],
            "findings": record(new_detections(), [], start.state),  # problems on the start page, before any step
            "steps_left": charter.max_steps,
            "failed_in_a_row": 0,
            "recoveries": 0,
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
