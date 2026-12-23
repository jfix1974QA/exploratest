"""
The regression packs, one for each target, and their versions. Each has its own version number, archive and counts, so a
change to one target's pack never touches another's.

Business rules:
1. When a new defect and its tests are added, the previous pack is archived and a new version is created.
2. When a defect and its tests have passed every regression run for a week (DAYS_TO_RETIRE days, in at least
   PASSES_TO_RETIRE runs), they are removed from the pack, the previous pack is archived, and a new version is created.

Versions are MAJOR.MINOR.PATCH, starting at 1.0.0:
- MAJOR: defects were retired, so the pack now covers less than the version before;
- MINOR: defects were added;
- PATCH: only tests around defects already in the pack were added.

found/<target>/pack.json holds the pack's current version and what changed in each one.
archive/<target>/regression-pack-<target>-v<version>.zip is the whole pack as it was in that version. Tests that are no longer in the pack can be added back by hand from there
(restore_defects): that is a new version too, and the defect's week of passing runs starts again.
"""

from __future__ import annotations

import ast
import json
import os
import re
import zipfile
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, NamedTuple

from .models import Model
from .store import now

DAYS_TO_RETIRE = 7
"""How many days the passing runs must cover, from the first of them to the latest."""
PASSES_TO_RETIRE = 3
"""The fewest runs that count as a week of passes, so that two runs a week apart are not enough."""
RETIRE_RULE = f"passed every regression run for a week (at least {PASSES_TO_RETIRE} runs over {DAYS_TO_RETIRE} days)"
FIRST_VERSION = "1.0.0"
ARCHIVE_NAME = re.compile(r"^regression-pack-[a-z0-9-]+-v\d+\.\d+\.\d+\.zip$")

_BUG_FILE = re.compile(r"^test_(fp_[0-9a-f]{8})\.py$")
_TEST = re.compile(r"^def (test_\w+)\(", re.M)
_TITLE = re.compile(r"^\s*title=(.+),\s*$", re.M)

Change = Literal["major", "minor", "patch"]


class PackDefect(Model):
    fingerprint: str
    target: str
    title: str


class PackVersion(Model):
    target: str
    version: str
    created_at: str
    summary: str
    run: str | None = None
    """The run that caused the change."""
    added: list[PackDefect] = []
    retired: list[PackDefect] = []
    defects: int
    tests: int
    archive: str | None = None
    """The archived copy of this version, relative to the pack folder; None while it is the current version."""


class PackManifest(Model):
    target: str
    version: str
    versions: list[PackVersion]
    """Oldest first; the last one is the current version."""


@dataclass
class DefectTests:
    """A defect in the pack: its own test and the tests around it."""

    defect: PackDefect
    files: list[Path]
    bug_test: str
    tests: list[str]
    """Every test id, the bug's own included."""


def _test_ids(pack: Path, file: Path) -> list[str]:
    rel = file.relative_to(pack).as_posix()
    return [f"{rel}::{name}" for name in _TEST.findall(file.read_text(encoding="utf-8"))]


def _title(source: str, default: str) -> str:
    m = _TITLE.search(source)
    try:
        return str(ast.literal_eval(m.group(1))) if m else default
    except (SyntaxError, ValueError):
        return default


def pack_targets(pack: Path) -> list[str]:
    """The targets that have, or have had, a pack."""
    return sorted({f.parent.name for f in (pack / "found").glob("*/*") if f.name == "pack.json" or _BUG_FILE.match(f.name)})


def pack_defects(pack: Path, target: str) -> list[DefectTests]:
    """The defects now in a target's pack, read from its test files."""
    out = []
    for file in sorted((pack / "found" / target).glob("test_fp_*.py")):
        m = _BUG_FILE.match(file.name)
        if not m:
            continue
        fingerprint = m.group(1).replace("_", "-")
        around = file.with_name(f"{file.stem}_around.py")
        files = [f for f in (file, around) if f.is_file()]
        defect = PackDefect(
            fingerprint=fingerprint, target=target, title=_title(file.read_text(encoding="utf-8"), fingerprint)
        )  # fmt: skip
        bug_test = f"{file.relative_to(pack).as_posix()}::{file.stem}"
        out.append(DefectTests(defect=defect, files=files, bug_test=bug_test, tests=[t for f in files for t in _test_ids(pack, f)]))
    return out


def read_manifests(pack: Path) -> dict[str, PackManifest]:
    """Every target's pack versions, by target."""
    found = {t: read_manifest(pack, t) for t in pack_targets(pack)}
    return {t: m for t, m in found.items() if m}


def read_manifest(pack: Path, target: str) -> PackManifest | None:
    """A target's pack versions. A pack from before versions existed is version 1.0.0; None if there has never been a pack."""
    file = pack / "found" / target / "pack.json"
    if file.is_file():
        return PackManifest.model_validate_json(file.read_text(encoding="utf-8"))
    defects = pack_defects(pack, target)
    if not defects:
        return None
    newest = max(f.stat().st_mtime for d in defects for f in d.files)
    first = PackVersion(
        target=target,
        version=FIRST_VERSION,
        created_at=datetime.fromtimestamp(newest, UTC).isoformat(timespec="seconds"),
        summary="The pack when versioning began",
        defects=len(defects),
        tests=sum(len(d.tests) for d in defects),
    )
    return PackManifest(target=target, version=FIRST_VERSION, versions=[first])


def next_version(version: str, change: Change) -> str:
    major, minor, patch = map(int, version.split("."))
    return {"major": f"{major + 1}.0.0", "minor": f"{major}.{minor + 1}.0", "patch": f"{major}.{minor}.{patch + 1}"}[change]


def _archive(pack: Path, target: str, version: str) -> str:
    """Zips the target's pack (a zip, so pytest never collects archived tests) and returns its path inside the pack."""
    folder = pack / "archive" / target
    folder.mkdir(parents=True, exist_ok=True)
    archive = folder / f"regression-pack-{target}-v{version}.zip"
    part = archive.with_suffix(".part")
    folders = (pack / "found" / target, pack / "quarantine" / target)
    files = [f for d in folders for f in sorted(d.rglob("*")) if f.is_file() and "__pycache__" not in f.parts]
    with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.relative_to(pack).as_posix())
    os.replace(part, archive)
    return archive.relative_to(pack).as_posix()


def change_pack(
    pack: Path,
    target: str,
    *,
    change: Change,
    summary: str,
    apply: Callable[[], None],
    added: Iterable[PackDefect] = (),
    retired: Iterable[PackDefect] = (),
    run: str | None = None,
) -> PackVersion:
    """Archives the current version, makes the change (apply), and records the new version. The archive always comes first."""
    before = read_manifest(pack, target)
    if before:
        before.versions[-1].archive = _archive(pack, target, before.version)
    apply()
    defects = pack_defects(pack, target)
    entry = PackVersion(
        target=target,
        version=next_version(before.version, change) if before else FIRST_VERSION,
        created_at=now(),
        summary=summary,
        run=run,
        added=list(added),
        retired=list(retired),
        defects=len(defects),
        tests=sum(len(d.tests) for d in defects),
    )
    manifest = PackManifest(target=target, version=entry.version, versions=[*(before.versions if before else []), entry])
    file = pack / "found" / target / "pack.json"
    file.parent.mkdir(parents=True, exist_ok=True)
    part = file.with_suffix(".part")
    part.write_text(json.dumps(manifest.to_json(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(part, file)
    return entry


# ── retiring defects ──────────────────────────────────────────────────────────────────────────────────────────────

RunOutcomes = tuple[str, Mapping[str, str]]
"""A regression run: when it started, and each test's outcome by test id."""


class Streak(NamedTuple):
    """The latest regression runs that a defect and its tests passed, with no failure between them."""

    passes: int = 0
    days: int = 0
    """From the first of those runs to the latest, in calendar days, so a nightly run that starts a few seconds early still counts."""

    @property
    def done(self) -> bool:
        return self.days >= DAYS_TO_RETIRE and self.passes >= PASSES_TO_RETIRE


def passing_streak(tests: DefectTests, runs: Iterable[RunOutcomes], since: str = "") -> Streak:
    """
    The regression runs in a row, up to the newest, that the defect and its tests have passed. runs: newest first.

    A run passes when the bug's own test passed and no test around it failed (one is skipped when the page no longer
    offers its variant). A run with only some of the defect's tests counts neither way, unless one of them failed.
    Runs up to `since` (when the defect was last added to the pack) are ignored, so a bug that comes back starts again.
    """
    passed: list[str] = []
    for started_at, outcomes in runs:
        if started_at <= since:
            break
        found = {t: outcomes[t] for t in tests.tests if t in outcomes}
        if "failed" in found.values() or found.get(tests.bug_test, "passed") != "passed":
            break
        if len(found) == len(tests.tests):
            passed.append(started_at)
    if not passed:
        return Streak()
    day = lambda at: datetime.fromisoformat(at).astimezone(UTC).date()  # noqa: E731
    return Streak(len(passed), (day(passed[0]) - day(passed[-1])).days)


def passing_streaks(pack: Path, target: str, runs: Sequence[RunOutcomes]) -> dict[str, Streak]:
    """The passing streak of each defect in a target's pack, by the id of its own test."""
    manifest = read_manifest(pack, target)
    added_at: dict[str, str] = {}
    for v in manifest.versions if manifest else []:
        for d in v.added:
            added_at[d.fingerprint] = v.created_at
    return {t.bug_test: passing_streak(t, runs, added_at.get(t.defect.fingerprint, "")) for t in pack_defects(pack, target)}


def retire_passed(
    pack: Path, target: str, runs: Sequence[RunOutcomes], run: str | None = None, only: Iterable[str] | None = None
) -> PackVersion | None:
    """
    Removes the defects whose tests have passed every run for a week, as a new version of the target's pack.
    only: consider just the defects that have a test among these ids (the tests of the run that just finished).
    """
    ran = None if only is None else set(only)
    streaks = passing_streaks(pack, target, runs)
    done = [
        t for t in pack_defects(pack, target) if streaks.get(t.bug_test, Streak()).done and (ran is None or not ran.isdisjoint(t.tests))
    ]
    if not done:
        return None

    def remove() -> None:
        for f in (f for t in done for f in t.files):
            f.unlink()

    return change_pack(
        pack,
        target,
        change="major",
        summary=f"Retired {len(done)} defect(s) and their {sum(len(t.tests) for t in done)} test(s): {RETIRE_RULE}",
        apply=remove,
        retired=[t.defect for t in done],
        run=run,
    )


# ── adding tests back by hand ─────────────────────────────────────────────────────────────────────────────────────

_ARCHIVED_BUG = re.compile(r"^found/([a-z0-9-]+)/test_(fp_[0-9a-f]{8})\.py$")


class ArchivedDefect(Model):
    """A defect that earlier versions of the pack held and the current one does not."""

    id: str
    """<target>/<fingerprint>"""
    defect: PackDefect
    version: str
    """The newest version that has it."""
    archive: str
    tests: int


def archived_defects(pack: Path, target: str) -> list[ArchivedDefect]:
    """The defects that can be added back to a target's pack: each from the newest archived version that has it."""
    manifest = read_manifest(pack, target)
    seen = {d.defect.fingerprint for d in pack_defects(pack, target)}
    out = []
    for v in reversed(manifest.versions if manifest else []):
        file = pack / v.archive if v.archive else None
        if file is None or not file.is_file():
            continue
        with zipfile.ZipFile(file) as z:
            names = set(z.namelist())
            for name in sorted(names):
                m = _ARCHIVED_BUG.match(name)
                if not m or m.group(1) != target:
                    continue
                fingerprint = m.group(2).replace("_", "-")
                if fingerprint in seen:
                    continue
                seen.add(fingerprint)
                source = z.read(name).decode("utf-8")
                around = name.replace(".py", "_around.py")
                tests = len(_TEST.findall(source)) + (len(_TEST.findall(z.read(around).decode("utf-8"))) if around in names else 0)
                defect = PackDefect(fingerprint=fingerprint, target=target, title=_title(source, fingerprint))
                out.append(
                    ArchivedDefect(id=f"{target}/{fingerprint}", defect=defect, version=v.version, archive=v.archive or "", tests=tests)
                )
    return out


def restore_defects(pack: Path, target: str, ids: Iterable[str]) -> PackVersion:
    """Adds archived defects and their tests back to a target's pack, as a new version. Raises ValueError for one that is not archived."""
    available = {a.id: a for a in archived_defects(pack, target)}
    wanted = list(dict.fromkeys(ids))
    unknown = [i for i in wanted if i not in available]
    if unknown or not wanted:
        raise ValueError(f"Not in an earlier version of the pack, or already in the pack: {', '.join(unknown) or '(none chosen)'}")
    chosen = [available[i] for i in wanted]

    def write() -> None:
        for a in chosen:
            with zipfile.ZipFile(pack / a.archive) as z:
                stem = f"found/{a.defect.target}/test_{a.defect.fingerprint.replace('-', '_')}"
                for name in (f"{stem}.py", f"{stem}_around.py"):
                    if name in z.namelist():
                        (pack / name).parent.mkdir(parents=True, exist_ok=True)
                        (pack / name).write_bytes(z.read(name))

    return change_pack(
        pack,
        target,
        change="minor",
        summary=f"Added back {len(chosen)} defect(s) by hand, with {sum(a.tests for a in chosen)} test(s)",
        apply=write,
        added=[a.defect for a in chosen],
    )


def retired_in(manifests: Iterable[PackManifest]) -> dict[str, str]:
    """The defects no longer in their packs: fingerprint → the version that retired them."""
    out: dict[str, str] = {}
    for v in (v for m in manifests for v in m.versions):
        for d in v.added:
            out.pop(d.fingerprint, None)
        for d in v.retired:
            out[d.fingerprint] = v.version
    return out
