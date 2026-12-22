"""The README and docs link only to files and headings that exist, and keep the sections CI fills in."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from exploratest.config import load_catalog, load_profile, plan_charters
from exploratest.testpack import read_test_pack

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
    assert [s["number"] for s in pack] == list(range(1, 11)) and all(s["mission"] for s in pack)
    tests = [t for s in pack for t in s["tests"]]
    assert len(tests) == len({t["id"] for t in tests}) == 58 and f"**{len(tests)} tests.**" in text
    # the contents table gives each section's number of tests
    assert [int(n) for n in re.findall(r"(?m)^\| \[\d+\..*\| (\d+) \|$", text)] == [len(s["tests"]) for s in pack]
    assert all(t["steps"] and t["expected"] and t["priority"] in ("P1", "P2", "P3") for t in tests)
    trf = next(t for t in tests if t["id"] == "TRF-02")
    assert trf["steps"] == ["Try 0.", "Try -1.", "Try -0.01."] and trf["charters"] == ["bank-transfer-boundaries"]
    # every approach the pack names exists, apart from "every banking approach"
    assert {t["id"] for t in tests if "Agent" in t["runBy"] and not t["charters"]} == {"RES-05"}
    assert {c for s in pack for c in s["charters"]} == {c.id for c in plan}
    assert read_test_pack(ROOT, "demo-shop", plan) == []
