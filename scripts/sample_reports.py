"""
Generates the QA reports in qa-reports/ from real runs against the Demo Shop, so the repository shows complete reports
before CI has built up its own history.

The sequence is a realistic release cycle:
  1. three explorations of the buggy shop (short, medium and full depth), which find bugs and add regression tests;
  2. the regression pack against the buggy shop: every test fails while its bug is present;
  3. the regression pack against the fixed shop (DEMO_SHOP_BUGS=off): every test passes, so each defect is verified fixed;
  4. a short exploration of the fixed shop, which finds nothing.

The pack and history database live in a temporary folder, so the repository's own regression pack is not touched.

    uv run python scripts/sample_reports.py
"""

from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from exploratest.regression import list_regression_tests, run_regression  # noqa: E402
from exploratest.report_site import PAGES  # noqa: E402
from exploratest.reports import FILES, REPORTS, generate  # noqa: E402
from exploratest.run import run_exploration  # noqa: E402


def main() -> None:
    out = ROOT / "qa-reports"
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        env = {"EXPLORATEST_REGRESSION_DIR": str(base / "pack"), "EXPLORATEST_DB": str(base / "history.db")}
        runs = base / "runs"
        for n, (mode, seed) in enumerate([("short", 1), ("medium", 3), ("full", 5)], 1):
            print(f"Exploration {n}: {mode} depth, buggy shop")
            run_exploration(
                target="demo-shop", mode=mode, decider="heuristic", seed=seed, out_dir=runs / f"explore-{n}",
                run_id=f"demo-explore-{n}", root=ROOT, env={**env, "DEMO_SHOP_BUGS": "on"}, log=lambda _: None,
            )  # fmt: skip
        ids = [t.id for t in list_regression_tests(ROOT, env)]
        print(f"Regression run 1: {len(ids)} tests, buggy shop")
        run_regression(
            ids=ids,
            out_dir=runs / "regression-1",
            run_id="demo-regression-1",
            root=ROOT,
            env={**env, "DEMO_SHOP_BUGS": "on"},
            log=lambda _: None,
        )
        print(f"Regression run 2: {len(ids)} tests, fixed shop")
        run_regression(
            ids=ids,
            out_dir=runs / "regression-2",
            run_id="demo-regression-2",
            root=ROOT,
            env={**env, "DEMO_SHOP_BUGS": "off"},
            log=lambda _: None,
        )
        print("Exploration 4: short depth, fixed shop")
        run_exploration(
            target="demo-shop", mode="short", decider="heuristic", seed=2, out_dir=runs / "explore-4",
            run_id="demo-explore-4", root=ROOT, env={**env, "DEMO_SHOP_BUGS": "off"}, log=lambda _: None,
        )  # fmt: skip

        for folder in ("demo-shop", "data"):
            shutil.rmtree(out / folder, ignore_errors=True)
        reports, _ = generate([runs], out, ROOT, env)
    print("\nIndex: qa-reports/index.html")
    for target, report in reports.items():
        s = report["sources"]
        print(f"{target}: {s['explorations']} exploration and {s['regressions']} regression runs")
        for key, title in REPORTS.items():
            print(f"  {title}: qa-reports/{target}/{PAGES[key]} (Markdown: qa-reports/{target}/{FILES[key]})")


if __name__ == "__main__":
    main()
