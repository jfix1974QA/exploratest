"""
A target's exploratory test pack, read from docs/<target>-exploratory-test-pack.md: sections of tests, each with its
steps, expected result, priority, category and who runs it, then the reference tables and lists. The document is the only copy, so the web app and GitHub agree.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from .config import Charter

_SECTION = re.compile(r"^## (\d+)\. (.+?)\n(.*?)(?=^## |^---$|\Z)", re.M | re.S)
_MISSION = re.compile(r"^\*\*Charter:\*\* ([^:(]+?)(?: \((\w+) priority\))?: (.+)$", re.M)
_ROW = re.compile(r"^\| ([A-Z]+-\d+) \|(.*)\|$", re.M)
_TITLES = re.compile(r"\*([^*]+)\*")


def _plain(markdown: str) -> str:
    return re.sub(r"[*`]", "", markdown).strip()


def _steps(cell: str) -> list[str]:
    """Splits "1. Try 0. 2. Try -1." into its steps. Numbers are matched in order, so the "0." that ends a sentence is not one."""
    steps, rest, n = [], cell.removeprefix("1. "), 2
    while f" {n}. " in rest:
        step, rest = rest.split(f" {n}. ", 1)
        steps.append(_plain(step))
        n += 1
    return [*steps, _plain(rest)]


def test_pack_file(root: Path | str, target: str) -> Path:
    return Path(root) / "docs" / f"{target}-exploratory-test-pack.md"


def _test(m: re.Match[str], ids: dict[str, str]) -> dict[str, Any]:
    test, steps, expected, priority, kind, run_by = (c.strip() for c in m[2].split(" | "))
    return {
        "id": m[1],
        "test": _plain(test),
        "steps": _steps(steps),
        "expected": _plain(expected),
        "priority": priority,
        "type": kind,
        "runBy": _plain(run_by),
        "charters": [ids[t] for t in _TITLES.findall(run_by) if t in ids],
    }


def read_test_pack(root: Path | str, target: str, charters: Iterable[Charter]) -> list[dict[str, Any]]:
    """The pack's sections; empty when the target has none. charters: the approaches the agent can run on the target."""
    file = test_pack_file(root, target)
    if not file.is_file():
        return []
    ids = {c.title: c.id for c in charters}
    sections = []
    for number, title, body in _SECTION.findall(file.read_text(encoding="utf-8")):
        said = dict(re.findall(r"^\*\*(Objective|Risk areas):\*\* (.+)$", body, re.M))
        tests = [_test(m, ids) for m in _ROW.finditer(body)]
        sections.append(
            {
                "number": int(number),
                "title": title,
                "objective": _plain(said.get("Objective", "")),
                "risks": [r.strip() for r in said.get("Risk areas", "").rstrip(".").split(";") if r.strip()],
                "missions": [
                    {"title": title, "priority": level or None, "mission": _plain(mission)}
                    for title, level, mission in _MISSION.findall(body)
                ],
                "tests": tests,
                "charters": list(dict.fromkeys(c for t in tests for c in t["charters"])),
            }
        )
    return sections


def read_reference(root: Path | str, target: str) -> list[dict[str, Any]]:
    """What follows the pack's sections: its execution template, defect classification, exit criteria and deliverables."""
    file = test_pack_file(root, target)
    parts = file.read_text(encoding="utf-8").split("\n---\n") if file.is_file() else []
    if len(parts) < 3:
        return []
    out = []
    for title, body in re.findall(r"^## (.+?)\n(.*?)(?=^## |\Z)", parts[2], re.M | re.S):
        rows = [[_plain(c) for c in r.split(" | ")] for r in re.findall(r"^\| (.+) \|$", body, re.M)]
        items = [_plain(i) for i in re.findall(r"^(?:-|\d+\.) (.+)$", body, re.M)]
        out.append({"title": title, "columns": rows[0] if rows else [], "rows": rows[1:], "items": items})
    return out
