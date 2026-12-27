"""
Scheduled runs. A schedule starts an exploration run or a regression run on chosen days of the week, at any number
of times a day (local time of the computer running Exploratest). Runs can still be started by hand at any time.

Schedules are kept in the SQLite store. The scheduler runs inside the web app (`exploratest serve` or the desktop
launcher): while the app is running, every due run starts, one at a time; a run that falls due while another is in
progress waits in a queue. Runs that fall due while the app is closed are not made up later.
"""

from __future__ import annotations

import re
import secrets
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, TypeAdapter, field_validator
from pydantic.alias_generators import to_camel

from .config import target_of_test
from .regression import TEST_ID

SLUG = r"^[a-z0-9-]+$"
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
_TIME = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def _test_id(value: str) -> str:
    if not TEST_ID.match(value):
        raise ValueError("not a regression test id")
    return value


TestId = Annotated[str, AfterValidator(_test_id)]


class ExploreRun(BaseModel):
    kind: Literal["explore"] = "explore"
    target: str = Field(pattern=SLUG)
    mode: Literal["short", "medium", "full"]
    charters: list[Annotated[str, Field(pattern=SLUG)]] | None = Field(default=None, max_length=50)
    decider: Literal["auto", "heuristic", "llm"] = "auto"
    seed: int = Field(default=1, ge=0, le=2**31)


class RegressionRun(BaseModel):
    kind: Literal["regression"]
    tests: list[TestId] = Field(min_length=1, max_length=5000)


class ScheduledExplore(BaseModel):
    kind: Literal["explore"] = "explore"
    target: str = Field(pattern=SLUG)
    mode: Literal["short", "medium", "full"]
    charters: list[Annotated[str, Field(pattern=SLUG)]] | None = Field(default=None, max_length=50)
    decider: Literal["auto", "heuristic", "llm"] = "auto"
    seed: int | None = Field(default=None, ge=0, le=2**31)
    """None: a new seed for every run, so each scheduled run explores differently."""


class ScheduledRegression(BaseModel):
    kind: Literal["regression"]
    tests: list[TestId] | None = Field(default=None, min_length=1, max_length=5000)
    """None: the whole pack as it is when the run starts (quarantined tests left out), so new tests are included."""
    target: str | None = Field(default=None, pattern=SLUG)
    """With no tests chosen: only this target's pack. None: every target's pack."""


ScheduledRun = Annotated[ScheduledExplore | ScheduledRegression, Field(discriminator="kind")]


class ScheduleSpec(BaseModel):
    """A schedule as the user defines it."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    name: str = Field(min_length=1, max_length=80)
    enabled: bool = True
    run: ScheduledRun
    days: list[int] = Field(min_length=1, max_length=7)
    """Days of the week: 0 = Monday … 6 = Sunday."""
    times: list[str] = Field(min_length=1, max_length=24)
    """Times of day, 24-hour HH:MM, local time."""

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("Enter a name")
        return v

    @field_validator("days")
    @classmethod
    def _days(cls, v: list[int]) -> list[int]:
        if any(d < 0 or d > 6 for d in v):
            raise ValueError("Days must be 0 (Monday) to 6 (Sunday)")
        return sorted(set(v))

    @field_validator("times")
    @classmethod
    def _times(cls, v: list[str]) -> list[str]:
        out = set()
        for t in v:
            t = t.strip()
            if re.fullmatch(r"\d:\d\d", t):
                t = "0" + t
            if not _TIME.match(t):
                raise ValueError(f'"{t}" is not a 24-hour time such as 06:00 or 18:30')
            out.add(t)
        return sorted(out)


_SPEC = TypeAdapter(ScheduleSpec)


def parse_spec(body: Any) -> ScheduleSpec:
    return _SPEC.validate_python(body)


def parse_days(text: str) -> list[int]:
    """'daily', 'weekdays', 'weekends' or a comma list such as 'mon,wed,fri'."""
    text = text.strip().lower()
    presets = {"daily": range(7), "every day": range(7), "weekdays": range(5), "weekends": range(5, 7)}
    if text in presets:
        return list(presets[text])
    days = []
    for part in filter(None, (p.strip()[:3] for p in text.split(","))):
        if part not in DAY_KEYS:
            raise ValueError(f'Unknown day "{part}": use mon, tue, wed, thu, fri, sat, sun, daily, weekdays or weekends')
        days.append(DAY_KEYS.index(part))
    return days


def describe_when(spec: ScheduleSpec) -> str:
    if spec.days == list(range(7)):
        days = "Every day"
    elif spec.days == list(range(5)):
        days = "Weekdays"
    elif spec.days == [5, 6]:
        days = "Weekends"
    else:
        days = ", ".join(DAY_NAMES[d] for d in spec.days)
    return f"{days} at {', '.join(spec.times)}"


def next_run_at(spec: ScheduleSpec, after: datetime) -> datetime | None:
    """The first time this schedule is due strictly after `after` (local, naive datetimes)."""
    times = [tuple(map(int, t.split(":"))) for t in spec.times]
    start = after.replace(second=0, microsecond=0)
    for offset in range(8):
        day = start.date() + timedelta(days=offset)
        if day.weekday() not in spec.days:
            continue
        for hh, mm in times:
            at = datetime(day.year, day.month, day.day, hh, mm)
            if at > after:
                return at
    return None


def resolve(run: ScheduledExplore | ScheduledRegression, pack: Callable[[], list[dict[str, Any]]]) -> ExploreRun | RegressionRun | None:
    """
    The run request a schedule makes now, or None if there is nothing to run: the regression pack is empty, or every
    test the schedule chose has been retired from it.
    """
    if isinstance(run, ScheduledExplore):
        seed = run.seed if run.seed is not None else secrets.randbelow(2**31)
        return ExploreRun(target=run.target, mode=run.mode, charters=run.charters, decider=run.decider, seed=seed)
    now = pack()
    if run.tests:
        known = {t["id"] for t in now}
        tests = [t for t in run.tests if t in known]
    else:
        tests = [t["id"] for t in now if not t.get("quarantined") and run.target in (None, target_of_test(t["id"]))]
    return RegressionRun(kind="regression", tests=tests) if tests else None


@dataclass
class Scheduler:
    """
    Checks the schedules every `interval` seconds and starts each due run. `start_run(schedule, request)` must
    return False when another run is in progress: the schedule then waits in the queue and starts when the app is
    free. `record(schedule_id, status, run_id)` notes what happened to each due run.
    """

    load: Callable[[], list[dict[str, Any]]]
    start_run: Callable[[dict[str, Any], ExploreRun | RegressionRun], bool]
    pack: Callable[[], list[dict[str, Any]]]
    record: Callable[[int, str, str | None], None]
    clock: Callable[[], datetime] = datetime.now
    interval: float = 20
    queue: list[int] = field(default_factory=list)
    last_check: datetime | None = None
    _wake: threading.Event = field(default_factory=threading.Event)
    _stop: threading.Event = field(default_factory=threading.Event)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def start(self) -> None:
        self.last_check = self.clock()
        threading.Thread(target=self._loop, name="scheduler", daemon=True).start()

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()

    def wake(self) -> None:
        """Check now, e.g. after a run finishes, so a queued schedule starts at once."""
        self._wake.set()

    def _loop(self) -> None:
        while not self._stop.is_set():
            self._wake.wait(self.interval)
            self._wake.clear()
            if self._stop.is_set():
                return
            try:
                self.tick()
            except Exception:  # noqa: BLE001, S110 - a bad schedule must never stop the scheduler; it retries next tick
                pass

    def tick(self, now: datetime | None = None) -> None:
        now = now or self.clock()
        with self._lock:
            since = self.last_check or now
            self.last_check = now
            schedules = {s["id"]: s for s in self.load()}
            for s in schedules.values():
                due = next_run_at(s["spec"], since)
                if s["spec"].enabled and due is not None and due <= now and s["id"] not in self.queue:
                    self.queue.append(s["id"])
            while self.queue:
                waiting = schedules.get(self.queue[0])
                if waiting is None or not waiting["spec"].enabled:  # deleted or paused while waiting
                    self.queue.pop(0)
                    continue
                request = resolve(waiting["spec"].run, self.pack)
                if request is None:
                    self.queue.pop(0)
                    chosen = getattr(waiting["spec"].run, "tests", None)
                    why = "none of its tests are in the regression pack any more" if chosen else "the regression pack is empty"
                    self.record(waiting["id"], f"skipped: {why}", None)
                    continue
                if not self.start_run(waiting, request):
                    return  # busy: try again when the current run finishes
                self.queue.pop(0)
