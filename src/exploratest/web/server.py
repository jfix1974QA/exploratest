"""
Exploratest web app: start exploration and regression runs, watch them live and review findings in the browser.
Binds to 127.0.0.1 only. Secrets (API keys, storefront passwords) stay in the server's environment and are
never sent to or accepted from the browser.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import threading
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Annotated, Any
from urllib.parse import parse_qs, unquote, urlsplit

from pydantic import Field, TypeAdapter, ValidationError

from ..claude_engine import KEY as CLAUDE_KEY
from ..config import (
    CATEGORIES,
    ConfigError,
    list_targets,
    load_catalog,
    load_profile,
    plan_charters,
    target_label,
    target_names,
    target_of_test,
)
from ..harvest import regression_pack_dir
from ..models import Model
from ..pack import (
    ARCHIVE_NAME,
    PASSES_TO_RETIRE,
    archived_defects,
    pack_targets,
    passing_streaks,
    read_manifests,
    restore_defects,
    retired_in,
)
from ..regression import list_regression_tests, run_regression
from ..reports import build_target_reports, catalog_and_areas, chart_blocks, load_history, render_chart, to_json
from ..run import new_run_id, run_exploration
from ..schedules import ExploreRun, RegressionRun, Scheduler, ScheduleSpec, describe_when, next_run_at, parse_spec
from ..store import Store, db_path, now
from ..testpack import read_reference, read_test_pack

STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/favicon.svg": ("favicon.svg", "image/svg+xml"),
}
EVIDENCE_TYPES = {
    ".png": "image/png",
    ".zip": "application/zip",
    ".har": "application/json",
    ".json": "application/json",
    ".log": "text/plain; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
}
CHARTER_IN_TEST = re.compile(r"""^\s*charter=["']([a-z0-9-]+)["']""", re.M)


def _read(file: Path) -> str:
    try:
        return file.read_text(encoding="utf-8")
    except OSError:
        return ""


SITE_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml; charset=utf-8",
    ".png": "image/png",
    ".py": "text/plain; charset=utf-8",
}
SECURITY_HEADERS = {
    "content-security-policy": "default-src 'self'; img-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; "
    "frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "x-frame-options": "DENY",
}
RUN_ID = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{4}$")
SLUG = r"^[a-z0-9-]+$"
MAX_LOG_LINES = 5000
MAX_BODY = 50_000
MAX_SCHEDULES = 100


StartRun = Annotated[ExploreRun | RegressionRun, Field(discriminator="kind")]
_START = TypeAdapter(StartRun)


def parse_start(body: Any) -> ExploreRun | RegressionRun:
    """A request without a kind is an exploration run (the original API)."""
    if isinstance(body, dict) and "kind" not in body:
        body = {**body, "kind": "explore"}
    return _START.validate_python(body)


def safe_join(base: Path, relative: str) -> Path | None:
    """The path inside base, or None if it would escape it or is not a valid file name (e.g. contains a null byte)."""
    if any(c in relative for c in "\x00\r\n"):
        return None
    try:
        root = base.resolve()
        full = (root / relative).resolve()
    except (OSError, ValueError):
        return None
    return full if full != root and full.is_relative_to(root) else None


@dataclass
class ActiveRun:
    meta: dict[str, Any]
    log: list[str] = field(default_factory=list)
    listeners: list[Any] = field(default_factory=list)
    cond: threading.Condition = field(default_factory=threading.Condition)
    done: bool = False


class WebApp:
    def __init__(self, root: Path, runs_dir: Path, public_dir: Path, env: Mapping[str, str]) -> None:
        self.root, self.runs_dir, self.public_dir, self.env = root, runs_dir, public_dir, dict(env)
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self.active: ActiveRun | None = None
        self.lock = threading.Lock()
        self.store = Store(db_path(root, self.env))
        self.origin = ""
        self._report: dict[str, dict[str, Any]] | None = None
        self.report_lock = threading.Lock()
        self._site = tempfile.TemporaryDirectory(prefix="exploratest-qa-reports-")
        self._site_built = False
        self.scheduler = Scheduler(
            load=self.store.schedules,
            start_run=self._start_scheduled,
            pack=self.regression_tests,
            record=self.store.record_schedule_run,
        )

    # ---------- schedules ----------

    def _start_scheduled(self, schedule: dict[str, Any], request: ExploreRun | RegressionRun) -> bool:
        trigger = {"type": "schedule", "scheduleId": schedule["id"], "name": schedule["spec"].name}
        meta = self.try_start(request, trigger)
        if meta is not None:
            self.store.record_schedule_run(schedule["id"], "running", meta["id"])
        return meta is not None

    def schedule_json(self, s: dict[str, Any]) -> dict[str, Any]:
        spec: ScheduleSpec = s["spec"]
        upcoming = next_run_at(spec, datetime.now()) if spec.enabled else None
        return {
            "id": s["id"],
            **spec.model_dump(by_alias=True, exclude_none=True),
            "when": describe_when(spec),
            "nextRunAt": upcoming.astimezone().isoformat(timespec="minutes") if upcoming else None,
            "queued": s["id"] in self.scheduler.queue,
            "lastRunAt": s["last_run_at"],
            "lastRunId": s["last_run_id"],
            "lastStatus": s["last_status"],
        }

    def report(self) -> dict[str, dict[str, Any]]:
        """Each target's QA reports, from every finished run in the runs folder (cached until the next run finishes)."""
        with self.report_lock:
            if self._report is None:
                history = load_history([self.runs_dir])
                charters, areas = catalog_and_areas(self.root, self.env)
                try:
                    pack = [t.to_json() for t in list_regression_tests(self.root, self.env)]
                except ConfigError:
                    pack = []
                manifests = read_manifests(regression_pack_dir(self.root, self.env))
                self._report = build_target_reports(history, charters, pack, areas, target_names(self.root), manifests)
            return self._report

    def report_site(self) -> Path:
        """The QA report pages (HTML, as published to GitHub Pages), built from the current reports."""
        report = self.report()
        with self.report_lock:
            if not self._site_built:
                from ..harvest import regression_pack_dir
                from ..report_site import write_target_reports

                out = Path(self._site.name)
                write_target_reports(report, out, target_names(self.root), regression_pack_dir(self.root, self.env), back_link="/#/new")
                self._site_built = True
            return Path(self._site.name)

    def list_schedules(self) -> list[dict[str, Any]]:
        return [self.schedule_json(s) for s in self.store.schedules()]

    def check_schedule(self, spec: ScheduleSpec) -> str | None:
        """Why the schedule's run could never start, or None."""
        run = spec.run
        try:
            if run.kind == "explore":
                load_profile(run.target, self.root, self.env)
            elif run.tests:
                known = {t["id"] for t in self.regression_tests()}
                unknown = [t for t in run.tests if t not in known]
                if unknown:
                    return f"Not in the regression pack: {', '.join(unknown)}"
        except ConfigError as err:
            return str(err)
        return None

    # ---------- runs ----------

    def read_meta(self, run_id: str) -> dict[str, Any] | None:
        active = self.active
        if active and active.meta["id"] == run_id:
            return active.meta
        file = self.runs_dir / run_id / "meta.json"
        return self.with_targets(json.loads(file.read_text(encoding="utf-8"))) if file.is_file() else None

    def run_targets(self, options: Mapping[str, Any]) -> list[str]:
        """The targets a run tests: an exploration's target, or the targets of a regression run's tests."""
        if options.get("kind") == "regression" or "tests" in options:
            tests = options.get("tests") or [t.id for t in list_regression_tests(self.root, self.env)]
            return sorted({t for t in map(target_of_test, tests) if t})
        return [options["target"]] if options.get("target") else []

    def with_targets(self, meta: dict[str, Any]) -> dict[str, Any]:
        """Adds the run's targets and how they are shown (runs from before targets were recorded included)."""
        if "targets" not in meta:
            try:
                meta["targets"] = self.run_targets(meta.get("options", {}))
            except ConfigError:
                meta["targets"] = []
        names = target_names(self.root)
        meta["targetLabels"] = [target_label(t, names) for t in meta["targets"]] or ["Unknown target"]
        return meta

    def list_runs(self) -> list[dict[str, Any]]:
        ids = [d.name for d in self.runs_dir.iterdir() if RUN_ID.match(d.name)]
        metas = [m for m in map(self.read_meta, ids) if m]
        active = self.active
        if active and not any(m["id"] == active.meta["id"] for m in metas):
            metas.append(active.meta)
        return sorted(metas, key=lambda m: m["id"], reverse=True)

    def list_targets(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for target in list_targets(self.root):
            try:
                p = load_profile(target, self.root, self.env)
                needs = " and ".join(p.missing_secrets(self.env)) or None
                out.append(
                    {
                        "id": target,
                        "name": p.name,
                        "baseUrl": p.base_url,
                        "areas": p.areas,
                        "budgets": p.budgets.model_dump(),
                        "needsSecret": needs,
                        "ai": {"name": "Claude", "model": p.ai.model, "key": CLAUDE_KEY, "ready": bool(self.env.get(CLAUDE_KEY))}
                        if p.ai
                        else None,
                    }
                )
            except ConfigError as err:
                out.append({"id": target, "name": target, "error": str(err)})
        return out

    def test_packs(self) -> list[dict[str, Any]]:
        """Each target's exploratory test pack in sections; a target with none written yet has no sections."""
        names = target_names(self.root)
        catalog, _ = load_catalog(self.root)
        titles = {c.id: c.title for c in catalog}
        out = []
        for t in self.list_targets():
            plan = [] if "error" in t else plan_charters(catalog, load_profile(t["id"], self.root, self.env), "full", list(titles))
            sections = read_test_pack(self.root, t["id"], plan)
            used = {c: titles[c] for s in sections for c in s["charters"]}
            out.append(
                {
                    "target": t["id"],
                    "targetLabel": target_label(t["id"], names),
                    "needsSecret": t.get("needsSecret"),
                    "ai": t.get("ai"),
                    "approaches": used,
                    "sections": sections,
                    "reference": read_reference(self.root, t["id"]),
                }
            )
        return out

    def regression_tests(self) -> list[dict[str, Any]]:
        bugs = {b["fingerprint"]: b for b in self.store.bugs()}
        out = []
        names = target_names(self.root)
        tests = list_regression_tests(self.root, self.env)
        try:
            catalog = {c.id: c for c in load_catalog(self.root)[0]}
        except ConfigError:
            catalog = {}
        # the approach (charter) that found each bug, from its test file's BUG; a test around a bug shares its bug's approach
        pack = regression_pack_dir(self.root, self.env)
        charter_of: dict[str, str] = {}
        for t in tests:
            if t.fingerprint and not t.around_of:
                m = CHARTER_IN_TEST.search(_read(pack / t.id.split("::")[0]))
                if m:
                    charter_of[t.fingerprint] = m.group(1)
        outcomes = self.store.regression_outcomes()
        streaks = {k: n for target in pack_targets(pack) for k, n in passing_streaks(pack, target, outcomes).items()}
        for t in tests:
            item = t.to_json()
            if t.id in streaks:
                item["passingStreak"] = streaks[t.id]
            item["target"] = target_of_test(t.id)
            item["targetLabel"] = target_label(item["target"], names)
            charter = catalog.get(charter_of.get(t.around_of or t.fingerprint or "", ""))
            item["approach"] = charter.title if charter else None
            item["category"] = charter.category if charter else "other"
            item["categoryName"] = CATEGORIES[charter.category] if charter else "Other tests"
            b = bugs.get(t.fingerprint or "")
            if b:
                item["history"] = {
                    k: b[k] for k in ("times_seen", "first_seen_at", "last_seen_at", "last_regression_outcome", "last_regression_at")
                }
            out.append(item)
        return out

    def archived_tests(self) -> list[dict[str, Any]]:
        """The defects from earlier versions of the packs that can be added back, with what is known about each."""
        pack = regression_pack_dir(self.root, self.env)
        names, retired = target_names(self.root), retired_in(read_manifests(pack).values())
        bugs = {b["fingerprint"]: b for b in self.store.bugs()}
        out = []
        for a in (a for target in pack_targets(pack) for a in archived_defects(pack, target)):
            b = bugs.get(a.defect.fingerprint)
            out.append(
                {
                    **a.to_json(),
                    "targetLabel": target_label(a.defect.target, names),
                    "retiredIn": retired.get(a.defect.fingerprint),
                    "severity": b["severity"] if b else None,
                    "lastRunAt": b["last_regression_at"] if b else None,
                    "lastOutcome": b["last_regression_outcome"] if b else None,
                }
            )
        return out

    def packs(self) -> list[dict[str, Any]]:
        """Each target's regression pack and its versions; a target with no bugs found yet has an empty one."""
        manifests = read_manifests(regression_pack_dir(self.root, self.env))
        names = target_names(self.root)
        return [
            {
                "target": t,
                "targetLabel": target_label(t, names),
                "passesToRetire": PASSES_TO_RETIRE,
                **(manifests[t].to_json() if t in manifests else {"version": None, "versions": []}),
            }
            for t in dict.fromkeys([*list_targets(self.root), *manifests])
        ]

    def emit(self, run: ActiveRun, line: str) -> None:
        with run.cond:
            run.log.append(line)
            if len(run.log) > MAX_LOG_LINES:
                del run.log[: len(run.log) - MAX_LOG_LINES]
            run.cond.notify_all()

    def finish(self, run: ActiveRun, **patch: Any) -> None:
        self._report, self._site_built = None, False  # the reports now include this run
        run.meta.update(patch, finishedAt=now())
        out = self.runs_dir / run.meta["id"]
        out.mkdir(parents=True, exist_ok=True)
        (out / "meta.json").write_text(json.dumps(run.meta, indent=2), encoding="utf-8")
        (out / "log.txt").write_text("\n".join(run.log), encoding="utf-8")
        with run.cond:
            run.done = True
            run.cond.notify_all()
        with self.lock:
            self.active = None
        trigger = run.meta.get("trigger", {})
        if trigger.get("type") == "schedule":
            self.store.record_schedule_run(trigger["scheduleId"], run.meta["status"], run.meta["id"])
        self.scheduler.wake()  # a queued schedule can start now

    def try_start(self, request: ExploreRun | RegressionRun, trigger: dict[str, Any] | None = None) -> dict[str, Any] | None:
        """Starts the run, or returns None if another run is in progress."""
        with self.lock:
            if self.active:
                return None
            return self.start_run(request, trigger)

    def start_run(self, request: ExploreRun | RegressionRun, trigger: dict[str, Any] | None = None) -> dict[str, Any]:
        run_id = new_run_id()
        run = ActiveRun(
            meta={
                "id": run_id,
                "status": "running",
                "options": request.model_dump(exclude_none=True),
                "targets": self.run_targets(request.model_dump(exclude_none=True)),
                "trigger": trigger or {"type": "manual"},
                "startedAt": now(),
            }
        )
        self.with_targets(run.meta)
        self.active = run
        out = self.runs_dir / run_id

        def work() -> None:
            log = lambda m: self.emit(run, m)  # noqa: E731
            try:
                summary: Model
                if isinstance(request, RegressionRun):
                    summary = run_regression(ids=request.tests, out_dir=out, run_id=run_id, root=self.root, env=self.env, log=log).summary
                else:
                    summary = run_exploration(
                        target=request.target, mode=request.mode, charters=request.charters, decider=request.decider, seed=request.seed,
                        out_dir=out, run_id=run_id, root=self.root, env=self.env, log=log,
                    ).summary  # fmt: skip
                self.finish(run, status="completed", summary=summary.to_json())
            except Exception as err:  # noqa: BLE001 - the run failed: show why in the app
                message = str(err) if isinstance(err, ConfigError) else f"{type(err).__name__}: {err}"
                self.emit(run, f"Run failed: {message}")
                self.finish(run, status="failed", error=message)

        threading.Thread(target=work, name=f"run-{run_id}", daemon=True).start()
        return run.meta


class Handler(BaseHTTPRequestHandler):
    server: WebServer
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass

    @property
    def app(self) -> WebApp:
        return self.server.app

    def _send(self, status: int, body: bytes, content_type: str, extra: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("content-type", content_type)
        self.send_header("content-length", str(len(body)))
        for k, v in {**SECURITY_HEADERS, **(extra or {})}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def json(self, status: int, data: Any) -> None:
        self._send(status, json.dumps(data).encode("utf-8"), "application/json; charset=utf-8", {"cache-control": "no-store"})

    def fail(self, status: int, message: str) -> None:
        self.json(status, {"error": message})

    def do_GET(self) -> None:
        self._safely(self._get)

    def do_POST(self) -> None:
        self._safely(self._post)

    def _safely(self, handler: Any) -> None:
        try:
            handler()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            self.close_connection = True
        except Exception:  # noqa: BLE001
            self.close_connection = True
            try:
                self.fail(500, "Internal error")
            except OSError:
                pass

    def _get(self) -> None:
        url = urlsplit(self.path)
        path = url.path
        if path in STATIC_FILES:
            name, content_type = STATIC_FILES[path]
            return self._send(200, (self.app.public_dir / name).read_bytes(), content_type, {"cache-control": "no-cache"})
        if path == "/api/targets":
            return self.json(200, self.app.list_targets())
        if path == "/api/regression":
            try:
                return self.json(200, self.app.regression_tests())
            except ConfigError as err:
                return self.fail(500, str(err))
        if path == "/api/regression/archived":
            return self.json(200, self.app.archived_tests())
        if path == "/api/test-packs":
            return self.json(200, self.app.test_packs())
        if path == "/api/regression/packs":
            return self.json(200, self.app.packs())
        archive = re.fullmatch(r"/api/regression/archive/([a-z0-9-]+)/([^/]+)", path)
        if archive:
            zipped = regression_pack_dir(self.app.root, self.app.env) / "archive" / archive.group(1) / archive.group(2)
            if not ARCHIVE_NAME.match(archive.group(2)) or not zipped.is_file():
                return self.fail(404, "No such archive")
            extra = {"cache-control": "no-store", "content-disposition": f'attachment; filename="{zipped.name}"'}
            return self._send(200, zipped.read_bytes(), "application/zip", extra)
        if path == "/api/bugs":
            return self.json(200, self.app.store.bugs())
        if path == "/api/charters":
            target = (parse_qs(url.query).get("target") or [""])[0]
            try:
                profile = load_profile(target, self.app.root, self.app.env)
                catalog, _ = load_catalog(self.app.root)
                plan = plan_charters(catalog, profile, "full", [c.id for c in catalog])  # every charter the target supports
                number = {c.id: i for i, c in enumerate(catalog, 1)}  # an approach's number is its place in the catalogue
            except ConfigError as err:
                return self.fail(400, str(err))
            return self.json(
                200,
                [
                    {
                        "id": c.id,
                        "number": number[c.id],
                        "title": c.title,
                        "area": c.area,
                        "category": c.category,
                        "categoryName": CATEGORIES[c.category],
                        "technique": c.technique,
                        "mission": c.mission.model_dump(by_alias=True),
                        "priority": c.priority,
                    }
                    for c in plan
                ],
            )
        if path == "/api/runs":
            return self.json(200, self.app.list_runs())
        if path == "/api/schedules":
            return self.json(200, self.app.list_schedules())
        if path == "/qa-reports":
            return self._send(301, b"", "text/plain", {"location": "/qa-reports/"})
        site = re.fullmatch(r"/qa-reports/([a-z0-9-]+/(?:(?:charts|evidence|scripts)/)?)?([A-Za-z0-9_-]+\.(?:html|css|svg|png|py))?", path)
        if site:
            folder = self.app.report_site()
            page = folder / (site.group(1) or "") / (site.group(2) or "index.html")
            if not page.is_file():
                return self.fail(404, "No such report file")
            return self._send(200, page.read_bytes(), SITE_TYPES[page.suffix], {"cache-control": "no-store"})
        if path == "/api/reports":
            return self.json(200, {t: to_json(r) for t, r in self.app.report().items()})
        chart = re.fullmatch(r"/api/reports/([a-z0-9-]+)/charts/([a-z0-9-]+)-(light|dark)\.svg", path)
        if chart:
            report = self.app.report().get(chart.group(1))
            block = next((b for b in chart_blocks(report) if b["name"] == chart.group(2)), None) if report else None
            if block is None:
                return self.fail(404, "No such chart")
            svg = render_chart(block, "dark" if chart.group(3) == "dark" else "light").encode("utf-8")
            return self._send(200, svg, "image/svg+xml; charset=utf-8", {"cache-control": "no-store"})

        m = re.fullmatch(r"/api/runs/([^/]+)(/events|/files/(.+))?", path)
        if not m:
            return self.fail(404, "Not found")
        run_id = m.group(1)
        meta = self.app.read_meta(run_id) if RUN_ID.match(run_id) else None
        if not meta:
            return self.fail(404, "Run not found")
        run_dir = self.app.runs_dir / run_id
        if m.group(2) == "/events":
            return self._events(run_id, meta, run_dir)
        if m.group(3):
            file = safe_join(run_dir, unquote(m.group(3)))
            evidence_type = EVIDENCE_TYPES.get(file.suffix.lower()) if file else None
            if file is None or evidence_type is None or not file.is_file():
                return self.fail(404, "File not found")
            extra = {"cache-control": "no-store", **({"content-disposition": "attachment"} if evidence_type == "application/zip" else {})}
            return self._send(200, file.read_bytes(), evidence_type, extra)

        def read(name: str) -> Any:
            f = run_dir / name
            return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None

        return self.json(200, {"meta": meta, "result": read("run.json"), "regression": read("regression.json")})

    def _events(self, run_id: str, meta: dict[str, Any], run_dir: Path) -> None:
        """Server-sent events: the run's log so far, then each new line live, then "end"."""
        self.send_response(200)
        for k, v in {"content-type": "text/event-stream", "cache-control": "no-store", **SECURITY_HEADERS}.items():
            self.send_header(k, v)
        self.end_headers()
        self.close_connection = True

        def write(chunk: str) -> None:
            self.wfile.write(chunk.encode("utf-8"))
            self.wfile.flush()

        active = self.app.active
        if active and active.meta["id"] == run_id:
            sent = 0
            while True:
                with active.cond:
                    while sent >= len(active.log) and not active.done:
                        active.cond.wait(timeout=15)
                        if sent >= len(active.log) and not active.done:
                            break  # keep-alive comment below
                    lines, done = active.log[sent:], active.done
                    sent += len(lines)
                for line in lines:
                    write(f"data: {json.dumps(line)}\n\n")
                if done:
                    write(f"event: end\ndata: {json.dumps(active.meta['status'])}\n\n")
                    return
                if not lines:
                    write(": keep-alive\n\n")
        else:
            log = run_dir / "log.txt"
            for line in log.read_text(encoding="utf-8").split("\n") if log.is_file() else []:
                write(f"data: {json.dumps(line)}\n\n")
            write(f"event: end\ndata: {json.dumps(meta['status'])}\n\n")

    def _same_origin_json(self) -> str | None:
        """State-changing requests must be JSON from this app's own origin (blocks cross-site form posts)."""
        if not (self.headers.get("content-type") or "").startswith("application/json"):
            return "Content-Type must be application/json"
        origin = self.headers.get("origin")
        if origin and origin not in (self.app.origin, self.app.origin.replace("127.0.0.1", "localhost")):
            return "Cross-origin requests are not allowed"
        return None

    def _post(self) -> None:
        length = int(self.headers.get("content-length") or 0)
        if length > MAX_BODY:
            self.close_connection = True
            return self.fail(413, "Request body too large")
        raw = self.rfile.read(length) if length else b""
        path = urlsplit(self.path).path
        route = (
            self._start
            if path == "/api/runs"
            else self._restore_tests
            if path == "/api/regression/restore"
            else self._save_schedule
            if path == "/api/schedules" or re.fullmatch(r"/api/schedules/\d+", path)
            else self._schedule_action
            if re.fullmatch(r"/api/schedules/\d+/(run|pause|resume|delete)", path)
            else None
        )
        if route is None:
            return self.fail(404, "Not found")
        bad = self._same_origin_json()
        if bad:
            return self.fail(403, bad)
        try:
            body = json.loads(raw or b"{}")
        except json.JSONDecodeError:
            return self.fail(400, "Request body is not valid JSON")
        try:
            return route(path, body)
        except ValidationError as err:
            return self.fail(
                400, "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg'].removeprefix('Value error, ')}" for e in err.errors())
            )

    def _start(self, _path: str, body: Any) -> None:
        request = parse_start(body)
        try:
            if isinstance(request, ExploreRun):
                load_profile(request.target, self.app.root, self.app.env)  # validate before starting
            else:
                known = {t["id"] for t in self.app.regression_tests()}
                unknown = [t for t in request.tests if t not in known]
                if unknown:
                    return self.fail(400, f"Not in the regression pack: {', '.join(unknown)}")
        except ConfigError as err:
            return self.fail(400, str(err))
        meta = self.app.try_start(request)
        if meta is None:
            return self.fail(409, "A run is already in progress. Wait for it to finish.")
        return self.json(202, meta)

    def _restore_tests(self, _path: str, body: Any) -> None:
        """POST /api/regression/restore {"target", "defects": ["<target>/<fingerprint>"]} adds tests from earlier versions of the target's pack back."""
        ids, target = (body.get("defects"), body.get("target")) if isinstance(body, dict) else (None, None)
        if not isinstance(target, str) or not re.match(SLUG, target):
            return self.fail(400, "Choose a target")
        if not isinstance(ids, list) or not ids or len(ids) > 500 or not all(isinstance(i, str) for i in ids):
            return self.fail(400, "Choose at least one defect to add")
        with self.app.lock:  # never change the pack under a run
            if self.app.active:
                return self.fail(409, "A run is in progress. Wait for it to finish, then add the tests.")
            try:
                new = restore_defects(regression_pack_dir(self.app.root, self.app.env), target, ids)
            except ValueError as err:
                return self.fail(400, str(err))
            self.app._report, self.app._site_built = None, False  # the reports list the pack's versions
        return self.json(201, new.to_json())

    def _save_schedule(self, path: str, body: Any) -> None:
        """POST /api/schedules creates a schedule; POST /api/schedules/<id> replaces one."""
        spec = parse_spec(body)
        problem = self.app.check_schedule(spec)
        if problem:
            return self.fail(400, problem)
        m = re.fullmatch(r"/api/schedules/(\d+)", path)
        if m:
            schedule_id = int(m.group(1))
            if not self.app.store.update_schedule(schedule_id, spec):
                return self.fail(404, "Schedule not found")
            status = 200
        else:
            if len(self.app.store.schedules()) >= MAX_SCHEDULES:
                return self.fail(400, f"There are already {MAX_SCHEDULES} schedules. Delete one first.")
            schedule_id, status = self.app.store.add_schedule(spec), 201
        saved = self.app.store.schedule(schedule_id)
        assert saved is not None
        return self.json(status, self.app.schedule_json(saved))

    def _schedule_action(self, path: str, _body: Any) -> None:
        m = re.fullmatch(r"/api/schedules/(\d+)/(\w+)", path)
        assert m is not None
        schedule_id, action = int(m.group(1)), m.group(2)
        s = self.app.store.schedule(schedule_id)
        if s is None:
            return self.fail(404, "Schedule not found")
        if action == "delete":
            self.app.store.delete_schedule(schedule_id)
            return self.json(200, {"deleted": schedule_id})
        if action in ("pause", "resume"):
            spec = s["spec"].model_copy(update={"enabled": action == "resume"})
            self.app.store.update_schedule(schedule_id, spec)
            saved = self.app.store.schedule(schedule_id)
            assert saved is not None
            return self.json(200, self.app.schedule_json(saved))
        # run: start the schedule's run now, by hand
        from ..schedules import resolve

        request = resolve(s["spec"].run, self.app.regression_tests)
        if request is None:
            return self.fail(400, "There is nothing to run: none of this schedule's tests are in the regression pack.")
        meta = self.app.try_start(request, {"type": "manual", "scheduleId": schedule_id, "name": s["spec"].name})
        if meta is None:
            return self.fail(409, "A run is already in progress. Wait for it to finish.")
        return self.json(202, meta)


class WebServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port: int, app: WebApp) -> None:
        super().__init__(("127.0.0.1", port), Handler)
        self.app = app
        app.origin = self.url

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}"


@dataclass
class RunningApp:
    server: WebServer
    thread: threading.Thread

    @property
    def url(self) -> str:
        return self.server.url

    def is_idle(self) -> bool:
        return self.server.app.active is None

    def wait(self) -> None:
        try:
            while self.thread.is_alive():
                self.thread.join(timeout=0.5)
        except KeyboardInterrupt:
            self.close()

    def close(self) -> None:
        self.server.app.scheduler.stop()
        self.server.shutdown()
        self.server.server_close()


def start_web_app(
    port: int = 4500,
    root: Path | str = ".",
    runs_dir: Path | str = "exploratest-runs",
    public_dir: Path | str | None = None,
    env: Mapping[str, str] | None = None,
) -> RunningApp:
    root = Path(root).resolve()
    app = WebApp(
        root, (root / runs_dir).resolve(), Path(public_dir) if public_dir else root / "web" / "public", os.environ if env is None else env
    )
    server = WebServer(port, app)
    thread = threading.Thread(target=server.serve_forever, name="web-app", daemon=True)
    thread.start()
    app.scheduler.start()
    return RunningApp(server, thread)
