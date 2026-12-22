"""The report pages never scroll sideways, however long the text the agent typed or the site logged."""

from __future__ import annotations

from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from exploratest.report_site import PAGES, STEP_COLUMNS, write_site

pytestmark = pytest.mark.slow

LONG = "a" * 1000
URL = "https://cdn.example.test/" + "x" * 300


def test_long_unbroken_text_never_makes_a_report_wider_than_the_page(tmp_path: Path) -> None:
    step = [1, f'Enter "{LONG}"', f'page.fill("{LONG}")', f"Accepts {LONG}", f"Logged {URL}", "As expected"]
    assert len(step) == len(STEP_COLUMNS)
    case = {"type": "record", "title": f"verify {URL}", "steps": {"columns": STEP_COLUMNS, "rows": [step]}, "actual": URL, "detail": LONG}
    plain = {"columns": ["#", "Step"], "rows": [[1, f'Enter "{LONG}"']]}
    defect = {"type": "record", "title": URL, "fields": [["Page", URL], ["Expected result", LONG], ["Actual result", URL]], "steps": plain}
    columns = ["ID", "Target", "Title", "Severity", "Priority", "Area", "Found by", "Status"]
    row = ["DEF-59CF6203", "Demo Shop (local) · demo-shop", URL, "Critical", "P1", "accessibility", "Accessibility", "Fixed (verified)"]
    register = {"type": "table", "caption": "Defect register", "columns": columns, "rows": [row]}
    report = {
        "generatedAt": "2026-12-22T00:00:00+00:00",
        "sources": {"explorations": 1, "regressions": 1},
        "targets": ["Demo Shop (local) · demo-shop"],
        "reports": {key: [case, defect, register] for key in PAGES},
    }
    write_site(report, tmp_path)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.goto((tmp_path / PAGES["defects"]).as_uri())
        page.evaluate("() => document.querySelectorAll('details').forEach((d) => { d.open = true; })")
        for width in (1440, 1100, 800, 375):
            page.set_viewport_size({"width": width, "height": 800})
            extra = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
            assert extra <= 0, f"{extra}px wider than a {width}px window"
        browser.close()
