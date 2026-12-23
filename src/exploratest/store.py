"""
SQLite history of runs, findings and regression results, and the run schedules (exploratest.db, or EXPLORATEST_DB).

Each bug is one row in `bugs`, keyed by fingerprint: when it was first and last found, how many runs found it,
its regression test, and that test's latest outcome (failed = the bug is still there, passed = fixed).
"""

from __future__ import annotations

import json
import os
import sqlite3
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .learning import Idea as SettledIdea
from .learning import Memory, Past, Problem, problem_state, settled_ideas

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL CHECK (kind IN ('explore', 'regression')),
  target TEXT,
  mode TEXT,
  decider TEXT,
  seed INTEGER,
  started_at TEXT NOT NULL,
  finished_at TEXT,
  charters INTEGER,
  findings INTEGER,
  tests_generated INTEGER,
  total INTEGER,
  passed INTEGER,
  failed INTEGER,
  out_dir TEXT
);
CREATE TABLE IF NOT EXISTS findings (
  run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  fingerprint TEXT NOT NULL,
  oracle TEXT NOT NULL,
  rule TEXT NOT NULL,
  severity TEXT NOT NULL,
  title TEXT NOT NULL,
  url TEXT NOT NULL,
  charter_id TEXT NOT NULL,
  deterministic INTEGER NOT NULL,
  occurrences INTEGER NOT NULL,
  PRIMARY KEY (run_id, fingerprint)
);
CREATE TABLE IF NOT EXISTS bugs (
  fingerprint TEXT PRIMARY KEY,
  target TEXT NOT NULL,
  title TEXT NOT NULL,
  oracle TEXT NOT NULL,
  severity TEXT NOT NULL,
  first_seen_run TEXT NOT NULL,
  first_seen_at TEXT NOT NULL,
  last_seen_run TEXT NOT NULL,
  last_seen_at TEXT NOT NULL,
  times_seen INTEGER NOT NULL,
  regression_test TEXT,
  last_regression_outcome TEXT,
  last_regression_at TEXT
);
CREATE TABLE IF NOT EXISTS regression_results (
  run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  test_id TEXT NOT NULL,
  fingerprint TEXT,
  title TEXT NOT NULL,
  outcome TEXT NOT NULL,
  duration_ms INTEGER NOT NULL,
  error TEXT,
  PRIMARY KEY (run_id, test_id)
);
CREATE TABLE IF NOT EXISTS sessions (
  run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  charter_id TEXT NOT NULL,
  status TEXT NOT NULL,
  steps INTEGER NOT NULL,
  PRIMARY KEY (run_id, charter_id)
);
CREATE TABLE IF NOT EXISTS hypotheses (
  run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  charter_id TEXT NOT NULL,
  statement TEXT NOT NULL,
  result TEXT NOT NULL,
  actual TEXT NOT NULL,
  position INTEGER NOT NULL,
  PRIMARY KEY (run_id, charter_id, statement)
);
CREATE TABLE IF NOT EXISTS schedules (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  spec TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  last_run_at TEXT,
  last_run_id TEXT,
  last_status TEXT
);
CREATE INDEX IF NOT EXISTS findings_fingerprint ON findings(fingerprint);
CREATE INDEX IF NOT EXISTS regression_fingerprint ON regression_results(fingerprint);
"""


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def db_path(root: Path | str = ".", env: Mapping[str, str] | None = None) -> Path:
    env = os.environ if env is None else env
    return Path(root, env.get("EXPLORATEST_DB") or "exploratest.db").resolve()


class Store:
    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def _db(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def record_exploration(self, run_id: str, result: Any, out_dir: Path | str) -> None:
        """Stores a finished exploration run (a RunResult) and updates each bug's history."""
        s = result.summary
        with self._db() as db:
            db.execute(
                "INSERT OR REPLACE INTO runs (id, kind, target, mode, decider, seed, started_at, finished_at, charters, findings, tests_generated, out_dir)"
                " VALUES (?, 'explore', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    run_id,
                    result.target,
                    result.mode,
                    result.decider,
                    result.seed,
                    result.started_at,
                    result.finished_at,
                    s.charters,
                    s.findings,
                    s.tests_generated,
                    str(out_dir),
                ),
            )
            self._record_sessions(db, run_id, result.sessions)
            tests = {t.fingerprint: t.file for t in result.regression_tests}
            for f in result.findings:
                db.execute(
                    "INSERT OR REPLACE INTO findings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        run_id,
                        f.fingerprint,
                        f.oracle,
                        f.rule,
                        f.severity,
                        f.title,
                        f.url,
                        f.charter_id,
                        int(f.deterministic),
                        f.occurrences,
                    ),
                )
                db.execute(
                    """INSERT INTO bugs (fingerprint, target, title, oracle, severity, first_seen_run, first_seen_at, last_seen_run, last_seen_at, times_seen, regression_test)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                       ON CONFLICT (fingerprint) DO UPDATE SET
                         last_seen_run = excluded.last_seen_run, last_seen_at = excluded.last_seen_at, times_seen = times_seen + 1,
                         regression_test = COALESCE(bugs.regression_test, excluded.regression_test)""",
                    (
                        f.fingerprint,
                        result.target,
                        f.title,
                        f.oracle,
                        f.severity,
                        run_id,
                        result.finished_at,
                        run_id,
                        result.finished_at,
                        tests.get(f.fingerprint),
                    ),
                )

    @staticmethod
    def _record_sessions(db: sqlite3.Connection, run_id: str, sessions: list[Any]) -> None:
        for s in sessions:
            db.execute("INSERT OR REPLACE INTO sessions VALUES (?, ?, ?, ?)", (run_id, s.charter_id, s.status, len(s.steps)))
            for n, idea in enumerate(settled_ideas(s.steps)):
                db.execute(
                    "INSERT OR REPLACE INTO hypotheses VALUES (?, ?, ?, ?, ?, ?)",
                    (run_id, s.charter_id, idea.statement, idea.result, idea.actual, n),
                )

    def _remember_older_runs(self, db: sqlite3.Connection, target: str) -> None:
        """Runs from before sessions were kept in the database are read once from their own folder, when it is still there."""
        from .run import RunResult

        older = db.execute(
            "SELECT id, out_dir FROM runs r WHERE kind = 'explore' AND target = ? AND out_dir IS NOT NULL AND charters > 0"
            " AND NOT EXISTS (SELECT 1 FROM sessions s WHERE s.run_id = r.id)",
            (target,),
        ).fetchall()
        for r in older:
            try:
                result = RunResult.model_validate_json(Path(r["out_dir"], "run.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if result.id == r["id"]:  # the folder may hold a newer run
                self._record_sessions(db, r["id"], result.sessions)

    def memory(self, target: str) -> Memory:
        """What every earlier exploration of a target learnt."""
        with self._db() as db:
            self._remember_older_runs(db, target)
            approaches: dict[str, Past] = {}
            for s in db.execute(
                "SELECT s.*, r.started_at FROM sessions s JOIN runs r ON r.id = s.run_id WHERE r.target = ? AND s.steps > 0 ORDER BY r.started_at DESC",
                (target,),
            ):
                past = approaches.setdefault(s["charter_id"], Past(last_run_at=s["started_at"]))
                past.runs += 1
                past.unfinished += s["status"] not in ("completed", "stopped-by-agent", "out-of-time")
            for h in db.execute(
                "SELECT h.* FROM hypotheses h JOIN runs r ON r.id = h.run_id WHERE r.target = ? ORDER BY r.started_at DESC, h.position",
                (target,),
            ):
                past = approaches.setdefault(h["charter_id"], Past())
                if h["statement"] not in {i.statement for i in past.ideas}:  # the newest answer counts
                    past.ideas.append(SettledIdea(h["statement"], h["result"], h["actual"]))
            problems = {
                b["fingerprint"]: Problem(
                    b["title"], b["severity"], problem_state(bool(b["deterministic"]), b["last_regression_outcome"]), b["charter_id"]
                )
                for b in db.execute(
                    "SELECT b.*, f.charter_id, f.deterministic FROM bugs b JOIN findings f ON f.fingerprint = b.fingerprint"
                    " AND f.run_id = b.last_seen_run WHERE b.target = ? ORDER BY b.last_seen_at DESC, b.fingerprint",
                    (target,),
                )
            }
        return Memory(approaches, problems)

    def record_regression(self, run_id: str, result: Any, started_at: str) -> None:
        """Stores a regression run (a RegressionResult) and each bug's latest regression outcome."""
        s = result.summary
        with self._db() as db:
            db.execute(
                "INSERT OR REPLACE INTO runs (id, kind, started_at, finished_at, total, passed, failed) VALUES (?, 'regression', ?, ?, ?, ?, ?)",
                (run_id, started_at, now(), s.total, s.passed, s.failed),
            )
            for t in result.tests:
                db.execute(
                    "INSERT OR REPLACE INTO regression_results VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (run_id, t.id, t.fingerprint, t.title, t.outcome, t.duration_ms, t.error),
                )
                if t.fingerprint and t.outcome in ("passed", "failed"):
                    db.execute(
                        "UPDATE bugs SET last_regression_outcome = ?, last_regression_at = ? WHERE fingerprint = ?",
                        (t.outcome, now(), t.fingerprint),
                    )

    def bugs(self, target: str | None = None) -> list[dict]:
        query = "SELECT * FROM bugs" + (" WHERE target = ?" if target else "") + " ORDER BY last_seen_at DESC, fingerprint"  # noqa: S608 - fixed text, values are bound
        with self._db() as db:
            return [dict(r) for r in db.execute(query, (target,) if target else ())]

    def bug(self, fp: str) -> dict | None:
        with self._db() as db:
            row = db.execute("SELECT * FROM bugs WHERE fingerprint = ?", (fp,)).fetchone()
            return dict(row) if row else None

    def runs(self, limit: int = 50) -> list[dict]:
        with self._db() as db:
            return [dict(r) for r in db.execute("SELECT * FROM runs ORDER BY started_at DESC LIMIT ?", (limit,))]

    def bug_timeline(self, fp: str) -> list[dict]:
        """Every run that found the bug or ran its regression test, oldest first."""
        with self._db() as db:
            rows = db.execute(
                """SELECT r.id AS run_id, r.started_at, 'found' AS event, NULL AS outcome FROM findings f JOIN runs r ON r.id = f.run_id WHERE f.fingerprint = ?
                   UNION ALL
                   SELECT r.id, r.started_at, 'regression', x.outcome FROM regression_results x JOIN runs r ON r.id = x.run_id WHERE x.fingerprint = ?
                   ORDER BY 2""",
                (fp, fp),
            )
            return [dict(r) for r in rows]

    def regression_outcomes(self, limit: int = 2000) -> list[tuple[str, dict[str, str]]]:
        """The latest regression runs (more than a busy week of them), newest first: when each started, and each test's outcome by test id."""
        with self._db() as db:
            runs = db.execute(
                "SELECT id, started_at FROM runs WHERE kind = 'regression' ORDER BY started_at DESC, rowid DESC LIMIT ?", (limit,)
            ).fetchall()
            return [
                (
                    r["started_at"],
                    dict(db.execute("SELECT test_id, outcome FROM regression_results WHERE run_id = ?", (r["id"],)).fetchall()),
                )
                for r in runs
            ]

    # ---------- schedules ----------

    def _schedule(self, row: sqlite3.Row) -> dict[str, Any]:
        from .schedules import parse_spec

        return {
            "id": row["id"],
            "spec": parse_spec(json.loads(row["spec"])),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "last_run_at": row["last_run_at"],
            "last_run_id": row["last_run_id"],
            "last_status": row["last_status"],
        }

    def schedules(self) -> list[dict[str, Any]]:
        with self._db() as db:
            return [self._schedule(r) for r in db.execute("SELECT * FROM schedules ORDER BY name COLLATE NOCASE, id")]

    def schedule(self, schedule_id: int) -> dict[str, Any] | None:
        with self._db() as db:
            row = db.execute("SELECT * FROM schedules WHERE id = ?", (schedule_id,)).fetchone()
            return self._schedule(row) if row else None

    def add_schedule(self, spec: Any) -> int:
        with self._db() as db:
            at = now()
            cur = db.execute(
                "INSERT INTO schedules (name, spec, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (spec.name, spec.model_dump_json(by_alias=True), at, at),
            )
            return int(cur.lastrowid or 0)

    def update_schedule(self, schedule_id: int, spec: Any) -> bool:
        with self._db() as db:
            cur = db.execute(
                "UPDATE schedules SET name = ?, spec = ?, updated_at = ? WHERE id = ?",
                (spec.name, spec.model_dump_json(by_alias=True), now(), schedule_id),
            )
            return cur.rowcount == 1

    def delete_schedule(self, schedule_id: int) -> bool:
        with self._db() as db:
            return db.execute("DELETE FROM schedules WHERE id = ?", (schedule_id,)).rowcount == 1

    def record_schedule_run(self, schedule_id: int, status: str, run_id: str | None = None) -> None:
        """Notes a scheduled run: started (status 'running'), finished (its status), or skipped (why)."""
        with self._db() as db:
            if run_id is None:
                db.execute("UPDATE schedules SET last_run_at = ?, last_status = ? WHERE id = ?", (now(), status, schedule_id))
            elif status == "running":
                db.execute(
                    "UPDATE schedules SET last_run_at = ?, last_run_id = ?, last_status = ? WHERE id = ?",
                    (now(), run_id, status, schedule_id),
                )
            else:  # the run finished: keep when it started
                db.execute("UPDATE schedules SET last_status = ? WHERE id = ? AND last_run_id = ?", (status, schedule_id, run_id))
