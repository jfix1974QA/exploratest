"""The README and docs link only to files and headings that exist, and keep the sections CI fills in."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from exploratest.config import CATEGORIES, load_catalog, load_profile, plan_charters
from exploratest.testpack import _steps, read_reference, read_test_pack

ROOT = Path(__file__).resolve().parents[2]
PAGES = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]


def headings(file: Path) -> set[str]:
    text = re.sub(r"```.*?```", "", file.read_text(encoding="utf-8"), flags=re.S)
    return {re.sub(r"[^\w\- ]", "", h.replace("`", "").strip().lower()).replace(" ", "-") for h in re.findall(r"(?m)^#{1,6} (.+)$", text)}


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.name)
def test_links_lead_somewhere(page: Path) -> None:
    text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.S)
    broken = []
    for link in [*re.findall(r"\]\(([^)\s]+)\)", text), *re.findall(r'href="([^"]+)"', text)]:
        if re.match(r"[a-z]+:", link):
            continue
        path, _, anchor = link.partition("#")
        file = (page.parent / path).resolve() if path else page
        if not file.exists() or (anchor and file.suffix == ".md" and anchor not in headings(file)):
            broken.append(link)
    assert not broken


def test_readme_keeps_the_sections_ci_fills_in() -> None:
    text = PAGES[0].read_text(encoding="utf-8")
    for name in ("BADGES", "STATS", "AI-EXAMPLE", "BUILDS", "UPDATED"):
        assert text.count(f"<!-- EXPLORATEST:{name}:START -->") == text.count(f"<!-- EXPLORATEST:{name}:END -->") == 1


def test_the_bank_test_pack_is_read_in_sections_with_the_agents_approaches() -> None:
    plan = plan_charters(load_catalog(ROOT)[0], load_profile("parabank", ROOT, {}), "full")
    pack = read_test_pack(ROOT, "parabank", plan)
    text = (ROOT / "docs" / "parabank-exploratory-test-pack.md").read_text(encoding="utf-8")
    assert [s["number"] for s in pack] == list(range(1, 14)) and all(s["objective"] and len(s["risks"]) >= 4 for s in pack)
    tests = [t for s in pack for t in s["tests"]]
    assert len(tests) == len({t["id"] for t in tests}) == 150 and f"**{len(tests)} tests**" in text
    # the contents table gives each section's number of tests
    assert [int(n) for n in re.findall(r"(?m)^\| \[\d+\..*\| (\d+) \|$", text)] == [len(s["tests"]) for s in pack]
    assert all(t["steps"] and t["expected"] and t["priority"] in ("P1", "P2", "P3") for t in tests)
    missions = {s["number"]: [m["title"] for m in s["missions"]] for s in pack if s["missions"]}
    assert missions[12] == ["Concurrent financial transactions", "Transaction failure and recovery", "Transaction atomicity"]
    assert set(missions) == {2, 5, 7, 9, 10, 12}
    login = next(t for t in tests if t["id"] == "AUTH-01")
    assert login["steps"] == ["Enter your username and password.", "Select Log In."] and login["charters"] == []
    negative = next(t for t in tests if t["test"] == "Attempt negative-value transfer")
    assert negative["steps"] == ["Enter -1 and submit.", "Enter -0.01 and submit."]
    # every approach the pack names exists, and every banking approach is used
    assert all(len(t["charters"]) == ("Agent" in t["runBy"]) for t in tests)
    assert {c for s in pack for c in s["charters"]} == {c.id for c in plan}
    assert read_test_pack(ROOT, "demo-shop", plan) == []


def test_a_step_that_ends_in_a_number_is_not_split() -> None:
    assert _steps("1. Try 0. 2. Try -1. 3. Try -0.01.") == ["Try 0.", "Try -1.", "Try -0.01."]


def test_the_bank_test_pack_ends_with_its_template_and_criteria() -> None:
    template, coverage, defects, criteria, deliverables = read_reference(ROOT, "parabank")
    # the coverage table agrees with the tests, the approaches and the charters
    plan = plan_charters(load_catalog(ROOT)[0], load_profile("parabank", ROOT, {}), "full")
    pack = read_test_pack(ROOT, "parabank", plan)
    types = [t["type"] for s in pack for t in s["tests"]]
    assert [r[0] for r in coverage["rows"]] == list(CATEGORIES.values())
    for (category, name), row in zip(CATEGORIES.items(), coverage["rows"], strict=True):
        assert int(row[3]) == types.count(name.split()[0]), name
        assert set(row[2].split("; ")) == {c.title for c in plan if c.category == category}, name
    listed = {m for row in coverage["rows"] for m in row[1].split("; ")}
    assert {m["title"] for s in pack for m in s["missions"]} == listed - {"Covered by the agent's approaches"}
    assert template["title"] == "Exploratory Testing Execution Template" and len(template["rows"]) == 12
    assert [r[0] for r in defects["rows"]] == ["Critical", "High", "Medium", "Low"]
    assert len(criteria["items"]) == 6 and len(deliverables["items"]) == 7
    assert read_reference(ROOT, "demo-shop") == []
