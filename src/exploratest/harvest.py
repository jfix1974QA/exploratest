"""
Turns every bug an exploration run finds into a pytest regression test, plus tests around it.

One test per bug (per target and fingerprint) is written to <pack>/found/<target>/test_<fingerprint>.py. It replays the
steps that revealed the bug and fails while the bug is present.

Tests around the bug, in test_<fingerprint>_around.py, cover what the bug or its fix may affect:
- neighbouring values: the same steps with values next to the one that triggered the bug;
- repeated: the steps done twice in a row, so state left by the first pass is exercised;
- refresh and back: the page reloaded and the browser's back button used after the steps;
- every check: the same steps with every check of the target watching, not only the one that found the bug.

A bug or around file that already exists is left alone, so reviewed or edited tests are never overwritten.
Adding tests archives the pack as it was and creates a new version of it (see pack.py).
The pack lives in tests/regression, or in EXPLORATEST_REGRESSION_DIR when that is set.
"""

from __future__ import annotations

import ast
import json
import os
import re
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from .models import Fill, Finding, Model, Step
from .pack import PackDefect, change_pack
from .store import now

FP = re.compile(r"^fp-[0-9a-f]{8}$")


class HarvestedTest(Model):
    fingerprint: str
    title: str
    file: str
    """Path relative to the regression pack folder."""
    status: Literal["created", "existing"]
    around_file: str | None = None
    """The tests around the bug, relative to the regression pack folder."""
    around: int = 0
    """How many tests around the bug this harvest added (0 when the file already existed)."""


class HarvestResult(Model):
    created: int
    existing: int
    tests: list[HarvestedTest]
    around_created: int = 0
    pack_version: str | None = None
    """The new version of the pack, when this harvest added tests to it."""


def regression_pack_dir(root: Path | str = ".", env: Mapping[str, str] | None = None) -> Path:
    env = os.environ if env is None else env
    return (Path(root) / (env.get("EXPLORATEST_REGRESSION_DIR") or Path("tests", "regression"))).resolve()


# The only statement shapes Exploratest writes, once every quoted string is blanked to "".
# Site text can only ever appear inside those quoted strings, never as code.
STEP_GRAMMAR = re.compile(
    r'^page\.(?:goto\(""\)|go_back\(\)|(?:(?:get_by_role\(""(?:, name="", exact=True)?\)|locator\(""\))\.)+(?:(?:dbl)?click\(\)|fill\(""\)|select_option\(label=""\)))$'
)
_STRING = re.compile(r'"(?:[^"\\\r\n]|\\.)*"')
_LINE_BREAKS = re.compile(r"[\r\n\u2028\u2029\x0b\x0c\x1c\x1d\x1e\x85]+")


def _single_call(code: str) -> bool:
    """Parses (never runs) the code: it must be exactly one expression statement."""
    try:
        tree = ast.parse(code, mode="exec")
    except SyntaxError:
        return False
    return len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr) and isinstance(tree.body[0].value, ast.Call)


def step_code(step: Step) -> str:
    """A step is emitted as code only if it is exactly one statement of a known shape; anything else becomes a comment."""
    code = step.code.strip()
    flat = _LINE_BREAKS.sub(" ", code)
    if flat != code or not STEP_GRAMMAR.match(_STRING.sub('""', code)) or not _single_call(code):
        return f"# step {step.index} not replayable: {flat[:200]}"
    if not step.ok:
        return f"# step {step.index} failed during exploration ({_LINE_BREAKS.sub(' ', step.error or '')[:120]}): {code}"
    return code


def _path_of(url: str) -> str:
    """Path relative to the target's base URL, e.g. "/cart?x=1"."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return "/"
    return (parts.path or "/") + (f"?{parts.query}" if parts.query else "")


def _docstring_text(s: str) -> str:
    return _LINE_BREAKS.sub(" ", s).replace("\\", "\\\\").replace('"""', '\\"\\"\\"')


def regression_test_source(finding: Finding, target: str, run: str | None = None, found_at: str | None = None) -> str:
    """The source of the regression test for one bug."""
    bug = {
        "fingerprint": finding.fingerprint,
        "title": _LINE_BREAKS.sub(" ", finding.title),
        "target": target,
        "oracle": finding.oracle,
        "rule": finding.rule,
        "severity": finding.severity,
        "start": _path_of(finding.steps[0].url_before if finding.steps else finding.url),
        "charter": finding.charter_id,
        "run": run or "",
        "found_at": found_at or now(),
    }
    name = "test_" + finding.fingerprint.replace("-", "_")
    steps = [step_code(s) for s in finding.steps] or ["pass  # found on the first page, before any step"]
    body = "\n".join(f"        {line}" for line in steps)
    fields = "\n".join(f"    {k}={v!r}," for k, v in bug.items())
    return f'''"""
Regression test generated by Exploratest from a bug found while exploring.
Bug: {_docstring_text(bug["title"])}
Found by the {bug["oracle"]} check ({bug["severity"]}) during charter {bug["charter"]}{f" in run {_docstring_text(run)}" if run else ""}.
It replays the steps that revealed the bug and fails while the bug is present.
"""

import pytest

from exploratest.regression_runtime import Bug, bug_replay

BUG = Bug(
{fields}
)


@pytest.mark.bug(fingerprint={json.dumps(bug["fingerprint"])}, severity={json.dumps(bug["severity"])}, oracle={json.dumps(bug["oracle"])}, target={json.dumps(target)})
def {name}() -> None:
    with bug_replay(BUG){" as page" if finding.steps else ""}:
{body}
'''


# ── tests around a bug ────────────────────────────────────────────────────────────────────────────────────────────

MAX_VALUES = 4
_FILL_CALL = re.compile(r'\.fill\("(?:[^"\\\r\n]|\\.)*"\)$')
_INT = re.compile(r"^-?\d+$")
_DECIMAL = re.compile(r"^-?(\d+\.\d*|\.\d+)$")


def neighbour_values(value: str) -> list[str]:
    """Values next to the one that triggered a bug: numbers on either side, zero and negative; text in other shapes."""
    v = value.strip()
    if _INT.match(v):
        n = int(v)
        values = [str(x) for x in (n - 1, n + 1, 0, -1, n * 10 if abs(n) > 1 else 100)]
    elif _DECIMAL.match(v):
        f = float(v)
        values = [f"{f - 0.01:.2f}", f"{f + 0.01:.2f}", "0", "-0.01"]
    else:
        swapped = value.lower() if value != value.lower() else value.upper()
        values = [swapped, f" {value} ", value * 2, ""]
    return list(dict.fromkeys(x for x in values if x != value))[:MAX_VALUES]


def _trigger(steps: list[Step]) -> int | None:
    """The fill most likely to have triggered the bug: the last exploratory value entered (not a valid filler value)."""
    fills = [i for i, s in enumerate(steps) if isinstance(s.action, Fill) and s.ok and _FILL_CALL.search(s.code)]
    exploratory = [i for i in fills if not steps[i].action.reason.startswith("valid value")]
    return (exploratory or fills)[-1] if fills else None


def _field_name(code: str) -> str:
    names = re.findall(r'name="((?:[^"\\]|\\.)*)"', code)
    return names[-1] if names else "the field"


def around_tests(finding: Finding) -> list[tuple[str, str, str, list[str]]]:
    """(name suffix, description, checks watched: "bug" or "all", step lines) for each test around a bug."""
    steps = [step_code(s) for s in finding.steps]
    out: list[tuple[str, str, str, list[str]]] = []
    i = _trigger(finding.steps)
    if i is not None:
        s = finding.steps[i]
        assert isinstance(s.action, Fill)
        field = _field_name(s.code)
        for n, value in enumerate(neighbour_values(s.action.value), 1):
            changed = s.model_copy(update={"code": _FILL_CALL.sub(f".fill({json.dumps(value)})", s.code)})
            variant = step_code(changed)
            if variant.startswith("#"):
                continue
            description = f'Neighbouring value {json.dumps(value)} in "{field}" instead of {json.dumps(s.action.value)}'
            out.append((f"value_{n}", description, "bug", [*steps[:i], variant, *steps[i + 1 :]]))
    if steps:
        out.append(("repeated", "The steps done twice in a row", "bug", [*steps, "page.goto(BUG.start)", *steps]))
    out.append(("refresh_and_back", "Refresh, then go back, after the steps", "bug", [*steps, "page.reload()", "page.go_back()"]))
    out.append(("every_check", "The same steps with every check watching", "all", steps))
    return out


_AROUND_HEADER = '''"""
Tests around a bug found by Exploratest: what the bug, or its fix, may affect.
Bug: {title}
Each test changes one thing about the steps that revealed the bug, and fails if a problem shows up. A test whose
steps the page no longer offers is skipped, not passed.
"""

import pytest

from exploratest.regression_runtime import Bug, around_replay

BUG = Bug(
{fields}
)
'''


def around_test_source(finding: Finding, target: str, run: str | None = None) -> str:
    """The source of the tests around one bug."""
    bug = {
        "fingerprint": finding.fingerprint,
        "title": _LINE_BREAKS.sub(" ", finding.title),
        "target": target,
        "oracle": finding.oracle,
        "rule": finding.rule,
        "severity": finding.severity,
        "start": _path_of(finding.steps[0].url_before if finding.steps else finding.url),
        "charter": finding.charter_id,
        "run": run or "",
        "found_at": now(),
    }
    fields = "\n".join(f"    {k}={v!r}," for k, v in bug.items())
    marker = ", ".join(f"{k}={json.dumps(bug[k])}" for k in ("fingerprint", "severity", "oracle")) + f", target={json.dumps(target)}"
    base = "test_" + finding.fingerprint.replace("-", "_") + "_around_"
    tests = []
    for suffix, description, watch, lines in around_tests(finding):
        body = "\n".join(f"        {line}" for line in lines) or "        pass  # the page as it loads"
        tests.append(
            f"@pytest.mark.bug({marker}, around={json.dumps(description)})\n"
            f"def {base}{suffix}() -> None:\n"
            f"    with around_replay(BUG, {json.dumps(description)}, watch={json.dumps(watch)}){' as page' if lines else ''}:\n"
            f"{body}\n"
        )
    header = _AROUND_HEADER.format(title=_docstring_text(bug["title"]), fields=fields)
    return header + "\n\n" + "\n\n".join(tests)


def harvest_findings(
    *,
    findings: list[Finding],
    target: str,
    root: Path | str = ".",
    env: Mapping[str, str] | None = None,
    run: str | None = None,
    log: Callable[[str], None] = lambda _: None,
) -> HarvestResult:
    """Writes a regression test for each deterministic bug that has none yet, as a new version of the target's pack."""
    if not re.match(r"^[a-z0-9-]+$", target):
        raise ValueError(f'Invalid target name "{target}"')
    pack = regression_pack_dir(root, env)
    tests = []
    writes: dict[Path, str] = {}
    new_defects: list[PackDefect] = []
    for f in findings:
        if not f.deterministic or not FP.match(f.fingerprint):
            continue  # judgement calls are for people to review, not regression tests
        file = pack / "found" / target / f"test_{f.fingerprint.replace('-', '_')}.py"
        rel = file.relative_to(pack).as_posix()
        status: Literal["created", "existing"] = "existing" if file.exists() else "created"
        if status == "created":
            writes[file] = regression_test_source(f, target, run)
            new_defects.append(PackDefect(fingerprint=f.fingerprint, target=target, title=_LINE_BREAKS.sub(" ", f.title)))
        around = file.with_name(f"{file.stem}_around.py")
        added = 0
        if not around.exists():  # bugs harvested before tests around them existed get them now
            writes[around] = around_test_source(f, target, run)
            added = len(around_tests(f))
        tests.append(
            HarvestedTest(
                fingerprint=f.fingerprint,
                title=f.title,
                file=rel,
                status=status,
                around_file=around.relative_to(pack).as_posix(),
                around=added,
            )
        )
    created = sum(1 for t in tests if t.status == "created")
    around_created = sum(t.around for t in tests)
    if tests:
        log(
            f"\n🧪 Regression pack: {created} new test(s) from this run's bugs, and {around_created} new test(s) around them."
            + (f" {len(tests) - created} bug(s) already had a test." if len(tests) > created else "")
        )
    version = None
    if writes:

        def write() -> None:
            for path, source in writes.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(source, encoding="utf-8")

        summary = (
            f"Added {created} defect(s), with {created + around_created} test(s)"
            if created
            else f"Added {around_created} test(s) around defects already in the pack"
        )
        entry = change_pack(pack, target, change="minor" if created else "patch", summary=summary, apply=write, added=new_defects, run=run)
        version = entry.version
        log(f"📦 {target} regression pack version {version}: {summary}. The version before it is in the pack's archive folder.")
    return HarvestResult(created=created, existing=len(tests) - created, tests=tests, around_created=around_created, pack_version=version)


def harvest_run_dir(
    run_dir: Path | str, root: Path | str = ".", env: Mapping[str, str] | None = None, log: Callable[[str], None] = lambda _: None
) -> HarvestResult:
    """Harvests a finished run from its run.json."""
    data = json.loads(Path(run_dir, "run.json").read_text(encoding="utf-8"))
    findings = [Finding.model_validate(f) for f in data["findings"]]
    return harvest_findings(findings=findings, target=data["target"], root=root, env=env, run=data.get("id") or Path(run_dir).name, log=log)
