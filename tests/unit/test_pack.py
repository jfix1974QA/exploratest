"""The regression pack's versions: a new one when defects are added, and when they have passed every run for a week."""

from __future__ import annotations

import json
import sqlite3
import zipfile
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from exploratest.harvest import harvest_findings
from exploratest.models import Finding
from exploratest.pack import (
    archived_defects,
    next_version,
    pack_defects,
    pack_targets,
    passing_streaks,
    read_manifest,
    read_manifests,
    restore_defects,
    retire_passed,
    retired_in,
)
from exploratest.regression import run_regression
from exploratest.schedules import ScheduledRegression, resolve

T = "demo-shop"
A, B = "fp-aaaaaaaa", "fp-bbbbbbbb"
FAKE = """import pytest

BUG = type("Bug", (), {{"title": "Bug {fp}"}})
MARK = dict(fingerprint="{fp}", severity="sev-low", oracle="console", target="demo-shop")


@pytest.mark.bug(**MARK{around})
def {name}() -> None:
    pass
"""


def finding(fp: str) -> Finding:
    return Finding(
        fingerprint=fp, oracle="broken-links", rule="404", severity="sev-medium", title=f"Bug {fp}", detail="", url="http://x/a",
        charter_id="landmark-navigation", steps=[], deterministic=True, occurrences=1,
    )  # fmt: skip


def harvest(pack: Path, *fps: str, target: str = T) -> str | None:
    env = {"EXPLORATEST_REGRESSION_DIR": str(pack)}
    return harvest_findings(findings=[finding(f) for f in fps], target=target, env=env, run="r").pack_version


def outcomes(pack: Path, *fps: str, **changed: str) -> dict[str, str]:
    """Every test of these defects passed, except those whose name ends with a key of `changed`."""
    ids = [t for d in pack_defects(pack, T) if d.defect.fingerprint in fps for t in d.tests]
    return {t: next((o for end, o in changed.items() if t.endswith(end)), "passed") for t in ids}


def later(n: int) -> str:
    """A run on a day after the pack was made."""
    return f"2999-01-{n:02d}T02:00:00+00:00"


def test_version_numbers_say_what_kind_of_change_was_made() -> None:
    assert [next_version("1.2.3", c) for c in ("major", "minor", "patch")] == ["2.0.0", "1.3.0", "1.2.4"]


def test_adding_a_defect_archives_the_pack_and_makes_a_new_version(tmp_path: Path) -> None:
    assert read_manifest(tmp_path, T) is None
    assert harvest(tmp_path, A) == "1.0.0"
    assert harvest(tmp_path, A) is None  # nothing new: the version stays
    assert harvest(tmp_path, A, B) == "1.1.0"
    manifest = read_manifest(tmp_path, T)
    assert manifest and manifest.version == "1.1.0"
    old, new = manifest.versions
    assert [d.fingerprint for d in new.added] == [B] and (old.defects, new.defects) == (1, 2) and new.archive is None
    with zipfile.ZipFile(tmp_path / (old.archive or "")) as z:  # the archive is the pack before the change
        assert sorted(z.namelist()) == [
            "found/demo-shop/pack.json", "found/demo-shop/test_fp_aaaaaaaa.py", "found/demo-shop/test_fp_aaaaaaaa_around.py",
        ]  # fmt: skip


def test_a_pack_from_before_versions_existed_is_archived_as_1_0_0(tmp_path: Path) -> None:
    harvest(tmp_path, A)
    (tmp_path / "found/demo-shop/pack.json").unlink()
    around = tmp_path / "found/demo-shop/test_fp_aaaaaaaa_around.py"
    around.unlink()
    assert harvest(tmp_path, A) == "1.0.1"  # only tests around a defect already in the pack were added
    assert around.is_file() and (tmp_path / "archive/demo-shop/regression-pack-demo-shop-v1.0.0.zip").is_file()


def test_a_defect_is_retired_only_after_a_week_of_passing_runs(tmp_path: Path) -> None:
    harvest(tmp_path, A, B)
    a_ok, both_ok = outcomes(tmp_path, A), outcomes(tmp_path, A, B)
    around_fails = {**both_ok, **outcomes(tmp_path, B, every_check="failed")}
    assert retire_passed(tmp_path, T, [(later(8), both_ok), (later(1), both_ok)]) is None  # a week, but only two runs
    assert retire_passed(tmp_path, T, [(later(n), both_ok) for n in (7, 6, 5, 4, 3, 2, 1)]) is None  # seven runs, but six days
    assert retire_passed(tmp_path, T, [(later(1), both_ok)] * 20) is None  # many runs on one day
    runs = [(later(1), both_ok), (later(4), both_ok)]
    runs.append((later(8), around_fails))  # a test around B fails, so B starts again
    new = retire_passed(tmp_path, T, runs[::-1], "run-3")
    assert new and new.version == "2.0.0" and [d.fingerprint for d in new.retired] == [A] and new.run == "run-3"
    assert [d.defect.fingerprint for d in pack_defects(tmp_path, T)] == [B]
    with zipfile.ZipFile(tmp_path / "archive/demo-shop/regression-pack-demo-shop-v1.0.0.zip") as z:
        assert "found/demo-shop/test_fp_aaaaaaaa.py" in z.namelist()  # and can be brought back
    assert retired_in(read_manifests(tmp_path).values()) == {A: "2.0.0"}
    assert set(a_ok).isdisjoint(t for d in pack_defects(tmp_path, T) for t in d.tests)


@pytest.mark.parametrize(
    ("changed", "streak"),
    [({}, (3, 2)), ({"every_check": "skipped"}, (3, 2)), ({"aaaaaaaa": "skipped"}, (0, 0)), ({"every_check": "failed"}, (0, 0))],
)
def test_what_counts_as_a_pass(tmp_path: Path, changed: dict[str, str], streak: tuple[int, int]) -> None:
    harvest(tmp_path, A)
    ok = outcomes(tmp_path, A)
    runs = [(later(3), outcomes(tmp_path, A, **changed)), (later(2), ok), (later(1), ok)]
    assert list(passing_streaks(tmp_path, T, runs).values()) == [streak]


def test_a_run_with_only_some_of_the_tests_does_not_count(tmp_path: Path) -> None:
    harvest(tmp_path, A)
    ok = outcomes(tmp_path, A)
    bug_only = dict(list(ok.items())[:1])
    runs = [(later(4), bug_only), (later(3), ok), (later(2), {}), (later(1), ok)]
    assert list(passing_streaks(tmp_path, T, runs).values()) == [(2, 2)]


def test_a_retired_defect_that_comes_back_starts_again(tmp_path: Path) -> None:
    harvest(tmp_path, A)
    manifest = (tmp_path / "found/demo-shop/pack.json").read_text(encoding="utf-8")
    (tmp_path / "found/demo-shop/pack.json").write_text(
        manifest.replace(manifest.split('"createdAt": "')[1][:19], "2020-01-01T00:00:00"), encoding="utf-8"
    )
    old = [(f"2020-01-0{n}T00:00:00+00:00", outcomes(tmp_path, A)) for n in (9, 5, 2)]
    assert retire_passed(tmp_path, T, old)
    assert harvest(tmp_path, A) == "2.1.0"
    assert list(passing_streaks(tmp_path, T, old).values()) == [(0, 0)] and retired_in(read_manifests(tmp_path).values()) == {}


def test_a_real_week_of_runs_retires_a_defect_and_record_it(tmp_path: Path) -> None:
    pack = tmp_path / "pack"
    folder = pack / "found" / "demo-shop"
    folder.mkdir(parents=True)
    (folder / "test_fp_aaaaaaaa.py").write_text(FAKE.format(fp=A, around="", name="test_fp_aaaaaaaa"), encoding="utf-8")
    around = FAKE.format(fp=A, around=', around="Repeated"', name="test_fp_aaaaaaaa_around_repeated")
    (folder / "test_fp_aaaaaaaa_around.py").write_text(around, encoding="utf-8")
    env = {"EXPLORATEST_REGRESSION_DIR": str(pack), "EXPLORATEST_DB": str(tmp_path / "h.db")}
    ids = [t for d in pack_defects(pack, T) for t in d.tests]
    log: list[str] = []
    runs = []
    for n in range(3):
        runs.append(run_regression(ids=ids, out_dir=tmp_path / str(n), run_id=f"r{n}", root=tmp_path, env=env, log=log.append))
        # as if it had run on an earlier night of the week
        ago = (datetime.now(UTC) - timedelta(days=(7, 3, 0)[n])).isoformat(timespec="milliseconds")
        with closing(sqlite3.connect(tmp_path / "h.db")) as db, db:
            db.execute("UPDATE runs SET started_at = ? WHERE id = ?", (ago, f"r{n}"))
    assert [r.summary.passed for r in runs] == [2, 2, 2]
    assert [r.pack_versions for r in runs] == [{T: "1.0.0"}] * 3 and [r.new_pack_versions for r in runs] == [{}, {}, {T: "2.0.0"}]
    assert [d.fingerprint for d in runs[2].retired] == [A] and pack_defects(pack, T) == []
    saved = json.loads((tmp_path / "2" / "regression.json").read_text(encoding="utf-8"))
    assert saved["newPackVersions"] == {T: "2.0.0"}
    assert any("1 defect(s) retired" in line for line in log)


def test_a_schedule_skips_chosen_tests_that_were_retired() -> None:
    gone, kept = "found/demo-shop/test_fp_aaaaaaaa.py::test_fp_aaaaaaaa", "found/demo-shop/test_fp_bbbbbbbb.py::test_fp_bbbbbbbb"
    pack = lambda: [{"id": kept}]  # noqa: E731
    request = resolve(ScheduledRegression(kind="regression", tests=[gone, kept]), pack)
    assert request and request.model_dump()["tests"] == [kept]
    assert resolve(ScheduledRegression(kind="regression", tests=[gone]), pack) is None


def test_a_retired_defect_can_be_added_back_by_hand(tmp_path: Path) -> None:
    harvest(tmp_path, A, B)
    assert archived_defects(tmp_path, T) == []  # everything is in the pack
    file = tmp_path / "found/demo-shop/test_fp_aaaaaaaa.py"
    file.write_text("# reviewed by a person\n" + file.read_text(encoding="utf-8"), encoding="utf-8")
    runs = [(later(n), outcomes(tmp_path, A)) for n in (8, 4, 1)]
    assert retire_passed(tmp_path, T, runs) and not file.exists()
    [gone] = archived_defects(tmp_path, T)
    assert (gone.id, gone.version, gone.tests, gone.defect.title) == (f"demo-shop/{A}", "1.0.0", 3, f"Bug {A}")
    for bad in ([], ["demo-shop/fp-cccccccc"], [f"demo-shop/{B}"], ["../../evil/fp-aaaaaaaa"]):
        with pytest.raises(ValueError, match="Not in an earlier version"):
            restore_defects(tmp_path, T, bad)
    new = restore_defects(tmp_path, T, [gone.id])
    assert new.version == "2.1.0" and [d.fingerprint for d in new.added] == [A] and new.defects == 2
    assert file.read_text(encoding="utf-8").startswith("# reviewed by a person")  # exactly as it was archived
    assert file.with_name("test_fp_aaaaaaaa_around.py").is_file() and archived_defects(tmp_path, T) == []
    # its earlier passes do not count, or the next run would retire it again
    past = [(f"2020-01-0{n}T00:00:00+00:00", outcomes(tmp_path, A)) for n in (9, 5, 1)]
    assert passing_streaks(tmp_path, T, past)["found/demo-shop/test_fp_aaaaaaaa.py::test_fp_aaaaaaaa"] == (0, 0)


def test_each_target_has_its_own_pack(tmp_path: Path) -> None:
    shop = "shopify-store"
    harvest(tmp_path, A)
    assert harvest(tmp_path, B, target=shop) == "1.0.0"  # its own numbering
    assert harvest(tmp_path, A, B) == "1.1.0"
    versions = {t: m.version for t, m in read_manifests(tmp_path).items()}
    assert versions == {T: "1.1.0", shop: "1.0.0"} and pack_targets(tmp_path) == [T, shop]
    with zipfile.ZipFile(tmp_path / "archive/demo-shop/regression-pack-demo-shop-v1.0.0.zip") as z:
        assert all(n.startswith("found/demo-shop/") for n in z.namelist())
    # every test of both packs passes for a week: retiring one target's defects leaves the other's alone
    everything = {t: "passed" for target in (T, shop) for d in pack_defects(tmp_path, target) for t in d.tests}
    assert retire_passed(tmp_path, T, [(later(n), everything) for n in (8, 4, 1)])
    assert pack_defects(tmp_path, T) == [] and len(pack_defects(tmp_path, shop)) == 1
    [a, b] = archived_defects(tmp_path, T)
    assert archived_defects(tmp_path, shop) == [] and {a.defect.target, b.defect.target} == {T}
    with pytest.raises(ValueError, match="Not in an earlier version"):
        restore_defects(tmp_path, shop, [a.id])  # never into another target's pack


def test_a_schedule_can_run_one_targets_pack() -> None:
    ids = ["found/demo-shop/test_fp_aaaaaaaa.py::test_fp_aaaaaaaa", "found/shopify-store/test_fp_bbbbbbbb.py::test_fp_bbbbbbbb"]
    pack = lambda: [{"id": i} for i in ids]  # noqa: E731
    one = resolve(ScheduledRegression(kind="regression", target="shopify-store"), pack)
    every = resolve(ScheduledRegression(kind="regression"), pack)
    assert one and every and (one.model_dump()["tests"], every.model_dump()["tests"]) == (ids[1:], ids)


def test_a_pack_too_long_for_a_windows_command_still_runs(tmp_path: Path) -> None:
    """Windows refuses a command longer than 32,767 characters, so the test ids must not be on the command line."""
    folder = tmp_path / "pack" / "found" / "demo-shop"
    folder.mkdir(parents=True)
    names = [f"test_fp_{'a' * 80}_{n}" for n in range(300)]
    (folder / "test_long.py").write_text("\n".join(f"def {name}() -> None: ..." for name in names), encoding="utf-8")
    ids = [f"found/demo-shop/test_long.py::{name}" for name in names]
    assert sum(len(i) for i in ids) > 32_767
    env = {"EXPLORATEST_REGRESSION_DIR": str(tmp_path / "pack"), "EXPLORATEST_DB": str(tmp_path / "h.db")}
    result = run_regression(ids=ids, out_dir=tmp_path / "out", root=tmp_path, env=env, log=lambda _: None)
    assert (result.summary.total, result.summary.passed) == (300, 300)
