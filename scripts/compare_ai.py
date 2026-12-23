"""
Compares Claude with the offline rules on the Demo Shop, whose planted bugs are known.

Both get the same number of sessions and steps (a short run), the same checks and the same starting pages. The rules take the
approaches with the highest priority; Claude plans its own. Neither is told that bugs were planted, or which, and each starts
with an empty memory. The rules run once for each seed, as one seed could be lucky. Claude runs once.

    uv run python scripts/compare_ai.py            the offline rules only: free
    uv run python scripts/compare_ai.py --claude   also Claude: charged to your Claude account, and stopped at --max-usd

Nothing is added to your run history or regression pack. Writes qa/ai-benchmark.json; --claude replaces its Claude result.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from exploratest.cli import load_dotenv
from exploratest.config import AiSettings
from exploratest.run import RunResult, run_exploration

ROOT = Path(__file__).resolve().parents[1]
RESULT = ROOT / "qa" / "ai-benchmark.json"
MODE = "short"
# dollars for a million tokens of claude-opus-5-6; input read from the cache is cheaper, but is counted at the full price
INPUT_USD, CACHE_WRITE_USD, OUTPUT_USD = 4.00, 5.00, 20.00

PLANTED = {
    "B1": ("A discount stays when the basket is emptied, so the total goes negative", "cart-math:"),
    "B2": ("A quantity above 10 gives a server error", "http-5xx:"),
    "B3": ("The About page has a script error", "page-errors:"),
    "B4": ("The newsletter email field has no label", "accessibility:label"),
    "B5": ("The Shipping link leads to a missing page", "broken-links:"),
}
"""The planted bugs, and the check that reports each. B4 and B5 are only checked by approaches that look for them."""


class OverBudget(Exception):
    pass


class Metered:
    """A Claude client that adds up the cost and makes no request once the limit could be passed."""

    def __init__(self, client: Any, limit: float) -> None:
        self.client, self.limit, self.usd, self.dearest, self.requests, self.stopped = client, limit, 0.0, 0.05, 0, False
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **request: Any) -> Any:
        if self.usd + 2 * self.dearest > self.limit:
            self.stopped = True
            raise OverBudget(f"the limit of ${self.limit:.2f} is near")
        reply = self.client.beta.messages.create(**request)
        u = reply.usage
        plain = u.input_tokens + (u.cache_read_input_tokens or 0)
        cost = (plain * INPUT_USD + (u.cache_creation_input_tokens or 0) * CACHE_WRITE_USD + u.output_tokens * OUTPUT_USD) / 1e6
        self.usd, self.dearest, self.requests = self.usd + cost, max(self.dearest, cost), self.requests + 1
        return reply


def score(result: RunResult) -> dict[str, Any]:
    """The planted bugs a run found, and at which step of its session; and everything else it reported."""
    found: dict[str, dict[str, Any]] = {}
    other = []
    for f in result.findings:
        bug = next((b for b, (_, check) in PLANTED.items() if f.deterministic and f"{f.oracle}:{f.rule}".startswith(check)), None)
        if bug is None:
            other.append({"title": f.title, "by": "AI judgement" if not f.deterministic else f.oracle, "severity": f.severity,
                          "approach": f.charter_id, "step": len(f.steps), "detail": f.detail})  # fmt: skip
        elif bug not in found or len(f.steps) < found[bug]["step"]:
            found[bug] = {"step": len(f.steps), "approach": f.charter_id}
    return {
        "found": found,
        "other": other,
        "steps": sum(len(s.steps) for s in result.sessions),
        "plan": [p.model_dump() for p in result.plan],
        "failed_steps": sum(1 for s in result.sessions for x in s.steps if not x.ok),
        "sessions": {s.charter_id: s.status for s in result.sessions},
    }


def explore(decider: Any, seed: int, out: Path, env: dict[str, str], client: Any = None) -> RunResult:
    lines: list[str] = []
    env = {**env, "EXPLORATEST_DB": str(out / "history.db")}  # a history of its own: no run may learn from another
    result = run_exploration(target="demo-shop", mode=MODE, decider=decider, seed=seed, out_dir=out, root=ROOT, env=env,
                             log=lines.append, harvest=False, client=client)  # fmt: skip
    (out / "run.log").write_text("\n".join(lines), encoding="utf-8")
    return result


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--claude", action="store_true", help="also run Claude (charged to your account)")
    p.add_argument("--max-usd", type=float, default=2.0, help="make no more requests when the cost nears this (default: 2)")
    p.add_argument(
        "--seeds", type=int, default=10, help="how many seeds the offline rules run with (default: 10; 0 keeps their saved results)"
    )
    p.add_argument("--out", help="folder for the evidence (default: a new temporary folder)")
    args = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(ROOT / ".env")
    out = Path(args.out or tempfile.mkdtemp(prefix="exploratest-compare-")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "DEMO_SHOP_BUGS": "on", "EXPLORATEST_DB": str(out / "history.db")}
    env.pop("EXPLORATEST_BASE_URL", None)

    saved = json.loads(RESULT.read_text(encoding="utf-8")) if RESULT.is_file() else {}
    saved["planted"] = {k: v[0] for k, v in PLANTED.items()}
    rules = []
    for seed in range(1, args.seeds + 1):
        rules.append({"seed": seed, **score(explore("heuristic", seed, out / f"rules-{seed}", env))})
        print(f"rules, seed {seed}: {rules[-1]['found']}", flush=True)
    if rules:
        saved["rules"] = rules
    if args.claude:
        from exploratest.claude_engine import connect

        settings = AiSettings(provider="claude")
        meter = Metered(connect(settings, env), args.max_usd)
        result = explore("claude", 1, out / "claude", env, meter)
        by_rules = sum(1 for s in result.sessions for x in s.steps if x.hypothesis is None)
        saved["claude"] = {
            "date": datetime.now(UTC).strftime("%Y-%m-%d"), "model": settings.model, "effort": settings.effort,
            **score(result), "steps_chosen_by_rules": by_rules, "requests": meter.requests, "usd": round(meter.usd, 2),
            "stopped_by_cost_limit": meter.stopped,
        }  # fmt: skip
        print(f"claude: {json.dumps(saved['claude'], ensure_ascii=False, indent=1)}")
    RESULT.write_text(json.dumps(saved, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"evidence: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
