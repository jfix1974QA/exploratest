"""
The regression pack: one pytest test per bug found while exploring (written by harvest.py to
tests/regression/found/, or EXPLORATEST_REGRESSION_DIR). Lists and runs the tests in a pytest subprocess,
with Allure results for each run.
"""

from __future__ import annotations

import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping
from datetime import datetime
from pathlib import Path
from typing import Literal

from .config import ConfigError
from .harvest import regression_pack_dir
from .models import Model
from .pack import RETIRE_RULE, PackDefect, read_manifests, retire_passed
from .store import Store, db_path, now

TEST_ID = re.compile(r"^(?!.*\.\.)[\w\-./]+\.py::\w+$")
"""A test's id: its file inside the pack and its name, e.g. found/demo-shop/test_fp_1a2b3c4d.py::test_fp_1a2b3c4d"""


class RegressionTest(Model):
    id: str
    file: str
    line: int
    title: str
    suite: str = ""
    tags: list[str] = []
    fingerprint: str | None = None
    around_of: str | None = None
    """For a test around a bug: that bug's fingerprint."""
    quarantined: bool = False


class RegressionTestResult(Model):
    id: str
    title: str
    file: str
    fingerprint: str | None = None
    around_of: str | None = None
    outcome: Literal["passed", "failed", "skipped"]
    duration_ms: int
    error: str | None = None


class RegressionSummary(Model):
    total: int
    passed: int
    failed: int
    flaky: int = 0
    skipped: int


class RegressionResult(Model):
    summary: RegressionSummary
    tests: list[RegressionTestResult]
    id: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    pack_versions: dict[str, str] = {}
    """The version of each target's pack that was run, by target."""
    retired: list[PackDefect] = []
    """Defects removed from the pack after this run, because they and their tests had passed every run for a week."""
    new_pack_versions: dict[str, str] = {}
    """The versions of the packs without them, by target."""


def _pytest(pack: Path, args: list[str], root: Path, env: Mapping[str, str], log: Callable[[str], None] | None) -> tuple[int, dict]:
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp, "report.json")
        # The arguments go in a file, one to a line: Windows refuses a command longer than 32,767 characters,
        # which a pack of a few hundred tests reaches.
        args_file = Path(tmp, "args.txt")
        args_file.write_text("\n".join(args), encoding="utf-8")
        command = [
            sys.executable, "-m", "pytest", f"@{args_file}",
            "--rootdir", str(pack), "--import-mode=importlib", "-p", "no:cacheprovider", "-p", "exploratest.pytest_plugin",
            "--xt-report", str(report),
        ]  # fmt: skip
        # The system environment (PATH, SystemRoot…) with this run's settings on top: a child process needs both.
        child_env = {**os.environ, **env, "EXPLORATEST_ROOT": str(root), "PYTHONIOENCODING": "utf-8", "NO_COLOR": "1"}
        if log is None:
            proc = subprocess.run(
                command, cwd=root, env=child_env, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
            )
            code, output = proc.returncode, proc.stdout + proc.stderr
        else:
            with subprocess.Popen(
                command,
                cwd=root,
                env=child_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
            ) as child:
                assert child.stdout is not None
                for line in child.stdout:
                    log(line.rstrip("\n"))
                code, output = child.wait(), ""
        if not report.exists():
            raise ConfigError(f"The regression pack could not be run (pytest exit code {code}). {output.strip()[-1500:]}")
        return code, json.loads(report.read_text(encoding="utf-8"))


def list_regression_tests(root: Path | str = ".", env: Mapping[str, str] | None = None) -> list[RegressionTest]:
    root = Path(root).resolve()
    env = dict(os.environ if env is None else env)
    pack = regression_pack_dir(root, env)
    if not pack.is_dir():
        return []
    code, report = _pytest(pack, [str(pack), "--collect-only", "-q"], root, env, None)
    if report["errors"]:
        raise ConfigError("The regression pack has errors: " + report["errors"][0].splitlines()[-1])
    if code not in (0, 5):  # 5: no tests collected
        raise ConfigError(f"Listing the regression pack failed (pytest exit code {code})")
    return [RegressionTest.model_validate(t) for t in report["tests"]]


def run_regression(
    *,
    ids: list[str],
    out_dir: Path | str,
    run_id: str | None = None,
    root: Path | str = ".",
    env: Mapping[str, str] | None = None,
    log: Callable[[str], None] = print,
) -> RegressionResult:
    """
    Runs the chosen tests and writes regression.json (and Allure results) to out_dir. Defects that have now passed
    every run for a week are then retired from the pack.
    """
    root = Path(root).resolve()
    env = dict(os.environ if env is None else env)
    bad = [i for i in ids if not TEST_ID.match(i)]
    if bad or not ids:
        raise ConfigError(f"Invalid test id(s): {', '.join(bad) or '(none)'}")
    pack = regression_pack_dir(root, env)
    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    started_at = now()
    # A unique id, so runs written to the same folder (such as CI's results/) stay apart in the reports' history.
    run_id = run_id or datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(2)
    ran = {i.split("/")[1] for i in ids if i.startswith("found/")}
    versions = {t: m.version for t, m in read_manifests(pack).items() if t in ran}
    log(f"Running {len(ids)} regression test(s)" + "".join(f"\n  {t} pack, version {v}" for t, v in versions.items()))
    targets = [f"{pack / i.split('::')[0]}::{i.split('::')[1]}" for i in ids]
    _, report = _pytest(pack, [*targets, "-v", "--alluredir", str(out / "allure-results")], root, env, log)
    for e in report["errors"]:
        log(f"Error: {e}")

    tests = [
        RegressionTestResult(
            id=t["id"], title=t["title"], file=t["file"], fingerprint=t.get("fingerprint"), around_of=t.get("aroundOf"),
            outcome=t.get("outcome", "skipped"), duration_ms=t.get("durationMs", 0), error=t.get("error"),
        )
        for t in report["tests"]
    ]  # fmt: skip
    if not tests and report["errors"]:
        raise ConfigError("The regression pack could not run. See the log for details.")
    summary = RegressionSummary(
        total=len(tests),
        passed=sum(1 for t in tests if t.outcome == "passed"),
        failed=sum(1 for t in tests if t.outcome == "failed"),
        skipped=sum(1 for t in tests if t.outcome == "skipped"),
    )
    result = RegressionResult(summary=summary, tests=tests, id=run_id, started_at=started_at, finished_at=now(), pack_versions=versions)
    save = lambda: (out / "regression.json").write_text(  # noqa: E731
        result.model_dump_json(by_alias=True, indent=2, exclude_none=True), encoding="utf-8"
    )
    save()
    store = Store(db_path(root, env))
    store.record_regression(run_id, result, started_at)
    log(
        f"\n{summary.passed} of {summary.total} passed"
        + (f", {summary.failed} failed" if summary.failed else "")
        + (f", {summary.skipped} skipped" if summary.skipped else "")
    )
    outcomes = store.regression_outcomes()
    for target in versions:
        try:
            new = retire_passed(pack, target, outcomes, run_id, only=[t.id for t in tests])
        except OSError as err:  # such as a test file open in another program: the results still stand, and the next run tries again
            log(f"Could not retire defects from the {target} pack: {err}")
            continue
        if new:
            result.retired += new.retired
            result.new_pack_versions[target] = new.version
            save()
            log(f"\n📦 {target} regression pack version {new.version}: {len(new.retired)} defect(s) retired: {RETIRE_RULE}:")
            for d in new.retired:
                log(f"  {d.fingerprint} {d.title}")
            log("Their tests are in the pack's archive folder.")
    return result
