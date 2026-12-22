"""Schedules: validation, due times, the scheduler's queue, and storage."""

from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from exploratest.schedules import (
    ExploreRun,
    RegressionRun,
    Scheduler,
    describe_when,
    next_run_at,
    parse_days,
    parse_spec,
    resolve,
)
from exploratest.store import Store

SAT = datetime(2026, 12, 19, 10, 0)  # a Saturday


def spec(**over: Any) -> Any:
    data: dict[str, Any] = {"name": "Nightly", "run": {"kind": "regression"}, "days": list(range(7)), "times": ["02:00"]}
    return parse_spec({**data, **over})


def test_a_schedule_is_tidied_and_checked() -> None:
    s = spec(name="  Nightly   pack ", days=[6, 0, 6], times=["14:00", "2:00", "02:00"])
    assert (s.name, s.days, s.times) == ("Nightly pack", [0, 6], ["02:00", "14:00"])
    for bad in (
        {"times": ["25:00"]},
        {"times": []},
        {"days": []},
        {"days": [7]},
        {"name": "   "},
        {"run": {"kind": "explore", "mode": "short", "target": "../x"}},
    ):
        with pytest.raises(ValidationError):
            spec(**bad)
    with pytest.raises(ValidationError):  # a regression schedule may name tests, but only real test ids
        spec(run={"kind": "regression", "tests": ["../../etc/passwd::x"]})


def test_days_can_be_written_in_words() -> None:
    assert parse_days("daily") == list(range(7))
    assert parse_days("weekdays") == [0, 1, 2, 3, 4]
    assert parse_days("Mon, wednesday,FRI") == [0, 2, 4]
    with pytest.raises(ValueError, match="Unknown day"):
        parse_days("someday")
    assert describe_when(spec(days=[0, 1, 2, 3, 4], times=["06:00", "18:00"])) == "Weekdays at 06:00, 18:00"
    assert describe_when(spec(days=[0, 2])) == "Monday, Wednesday at 02:00"


def test_the_next_run_is_the_first_chosen_day_and_time_after_now() -> None:
    s = spec(days=[5, 0], times=["09:00", "18:30"])  # Saturday and Monday
    assert next_run_at(s, SAT) == datetime(2026, 12, 19, 18, 30)  # later today
    assert next_run_at(s, datetime(2026, 12, 19, 18, 30)) == datetime(2026, 12, 21, 9, 0)  # strictly after: on to Monday
    assert next_run_at(spec(days=[5], times=["09:00"]), SAT) == datetime(2026, 12, 26, 9, 0)  # a week later


def test_a_schedule_makes_the_run_it_describes() -> None:
    pack = [{"id": "found/a/test_fp_1.py::test_fp_1"}, {"id": "quarantine/test_fp_2.py::test_fp_2", "quarantined": True}]
    whole = resolve(spec().run, lambda: pack)
    assert whole == RegressionRun(kind="regression", tests=["found/a/test_fp_1.py::test_fp_1"])  # quarantined left out
    assert resolve(spec().run, lambda: []) is None  # nothing to run yet
    explore = spec(run={"kind": "explore", "target": "demo-shop", "mode": "short"}).run
    a, b = resolve(explore, list), resolve(explore, list)
    assert isinstance(a, ExploreRun) and isinstance(b, ExploreRun) and a.seed != b.seed  # a new seed each run
    fixed = resolve(spec(run={"kind": "explore", "target": "demo-shop", "mode": "short", "seed": 7}).run, list)
    assert isinstance(fixed, ExploreRun) and fixed.seed == 7


class FakeApp:
    def __init__(self) -> None:
        self.schedules: list[dict[str, Any]] = []
        self.busy = False
        self.started: list[tuple[str, Any]] = []
        self.records: list[tuple[int, str]] = []

    def add(self, sid: int, **over: Any) -> None:
        self.schedules.append({"id": sid, "spec": spec(name=f"s{sid}", **over)})

    def start(self, s: dict[str, Any], request: Any) -> bool:
        if self.busy:
            return False
        self.started.append((s["spec"].name, request))
        return True

    def scheduler(self) -> Scheduler:
        pack = [{"id": "found/a/test_fp_1.py::test_fp_1"}]
        return Scheduler(
            load=lambda: self.schedules,
            start_run=self.start,
            pack=lambda: pack,
            record=lambda i, status, _: self.records.append((i, status)),
        )


def test_the_scheduler_starts_each_due_run_once() -> None:
    app = FakeApp()
    app.add(1, times=["10:05", "10:20"])
    app.add(2, times=["11:00"])
    sched = app.scheduler()
    sched.last_check = SAT
    sched.tick(datetime(2026, 12, 19, 10, 4))
    assert app.started == []
    sched.tick(datetime(2026, 12, 19, 10, 6))
    sched.tick(datetime(2026, 12, 19, 10, 7))  # same occurrence: not again
    assert [name for name, _ in app.started] == ["s1"]
    sched.tick(datetime(2026, 12, 19, 10, 21))  # the second time today
    assert [name for name, _ in app.started] == ["s1", "s1"]


def test_a_due_run_waits_while_another_run_is_going() -> None:
    app = FakeApp()
    app.add(1, times=["10:05"])
    app.add(2, times=["10:05"])
    sched = app.scheduler()
    sched.last_check = SAT
    app.busy = True
    sched.tick(datetime(2026, 12, 19, 10, 6))
    assert app.started == [] and sched.queue == [1, 2]
    app.busy = False
    sched.tick(datetime(2026, 12, 19, 10, 7))  # first queued run starts; the app is then busy again
    assert [name for name, _ in app.started] == ["s1", "s2"]  # the fake app is free again at once
    assert sched.queue == []


def test_paused_deleted_and_empty_schedules_do_not_run() -> None:
    app = FakeApp()
    app.add(1, times=["10:05"], enabled=False)
    app.add(2, times=["10:05"])
    sched = app.scheduler()
    sched.pack = list  # an empty regression pack
    sched.last_check = SAT
    sched.tick(datetime(2026, 12, 19, 10, 6))
    assert app.started == [] and app.records == [(2, "skipped: the regression pack is empty")]
    app.busy = True
    app.add(3, times=["11:00"], run={"kind": "explore", "target": "demo-shop", "mode": "short"})
    sched.tick(datetime(2026, 12, 19, 11, 1))
    assert sched.queue == [3]
    app.schedules = [s for s in app.schedules if s["id"] != 3]  # deleted while waiting
    app.busy = False
    sched.tick(datetime(2026, 12, 19, 11, 2))
    assert app.started == [] and sched.queue == []


def test_schedules_are_kept_in_the_sqlite_store(tmp_path: Path) -> None:
    store = Store(tmp_path / "x.db")
    sid = store.add_schedule(spec(name="Nightly"))
    assert store.update_schedule(sid, spec(name="Nightly pack", enabled=False))
    saved = store.schedule(sid)
    assert saved is not None and saved["spec"].name == "Nightly pack" and not saved["spec"].enabled
    store.record_schedule_run(sid, "running", "20261219-020000-abcd")
    store.record_schedule_run(sid, "completed", "20261219-020000-abcd")
    saved = store.schedule(sid)
    assert saved is not None and (saved["last_run_id"], saved["last_status"]) == ("20261219-020000-abcd", "completed")
    assert [s["id"] for s in store.schedules()] == [sid]
    assert store.delete_schedule(sid) and store.schedule(sid) is None
