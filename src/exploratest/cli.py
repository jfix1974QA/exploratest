"""exploratest command line."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .config import MODES, ConfigError

DESCRIPTION = "Exploratest: agentic AI exploratory testing"
ENV_HELP = "Environment: OPENAI_API_KEY, EXPLORATEST_MODEL, ANTHROPIC_API_KEY (ParaBank), EXPLORATEST_BASE_URL, SHOPIFY_STOREFRONT_PASSWORD, PARABANK_USERNAME, PARABANK_PASSWORD (see README). A .env file in the current folder is loaded automatically."


def load_dotenv(path: Path = Path(".env")) -> None:
    """Loads KEY=VALUE lines from .env into the environment (existing variables win)."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip().removeprefix("export ").strip(), value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key and value:
            os.environ.setdefault(key, value)


def _port(value: str) -> int:
    port = int(value) if value.isdigit() else -1
    if not 0 <= port <= 65535:
        raise argparse.ArgumentTypeError("must be a number from 0 to 65535")
    return port


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="exploratest", description=DESCRIPTION, epilog=ENV_HELP)
    sub = p.add_subparsers(dest="command", required=True)

    e = sub.add_parser("explore", help="Run exploratory sessions against a target", epilog=ENV_HELP)
    e.add_argument("--target", default="demo-shop", help="Target profile in targets/<name>/profile.yaml (default: demo-shop)")
    e.add_argument("--mode", choices=MODES, default="short", help="Exploration depth (default: short)")
    e.add_argument("--charter", action="append", help="Only run this charter (repeatable)")
    e.add_argument(
        "--decider",
        choices=["auto", "heuristic", "llm", "claude"],
        default="auto",
        help="auto uses OpenAI when OPENAI_API_KEY is set; claude uses Claude on any target and is charged to your account (default: auto)",
    )
    e.add_argument("--seed", type=int, default=1, help="Seed for reproducible heuristic runs (default: 1)")
    e.add_argument("--out", default="exploratest-out", help="Output folder (default: exploratest-out)")
    e.add_argument("--headed", action="store_true", help="Show the browser")
    e.add_argument("--fail-on-findings", action="store_true", help="Exit with code 1 if anything was found")
    e.add_argument("--no-harvest", action="store_true", help="Do not turn the bugs found into regression tests")
    e.add_argument("--diff-base", help="Accepted for CI; risk ranking from the diff arrives in v0.3")

    h = sub.add_parser("harvest", help="Turn a finished run's bugs into regression tests (runs do this automatically)")
    h.add_argument("--in", dest="run_dir", default="exploratest-out", help="Folder of a finished exploration run")

    r = sub.add_parser("regression", help="Run the regression pack (one test per bug found)")
    r.add_argument("tests", nargs="*", help="Test ids to run (default: every test not quarantined)")
    r.add_argument("--target", help="Only this target's pack (default: every target's)")
    r.add_argument("--out", default="exploratest-regression", help="Output folder (default: exploratest-regression)")

    rep = sub.add_parser(
        "report",
        help="Write the QA reports (exploratory and regression execution, test scenarios, defect and QA summary) as Markdown with charts",
    )
    rep.add_argument(
        "runs", nargs="*", default=["exploratest-runs", "exploratest-out", "exploratest-regression"],
        help="Run folders, or folders of runs, to report on (default: the web app's runs and the CLI's output folders)",
    )  # fmt: skip
    rep.add_argument("--out", default="qa-reports", help="Folder for the reports (default: qa-reports, committed to GitHub)")

    pk = sub.add_parser("pack", help="Versions of the regression pack: what each added or retired, and its archive")
    pk.add_argument("--archived", action="store_true", help="List the defects in earlier versions that are not in the pack now")
    pk.add_argument(
        "--add", action="append", metavar="TARGET/FINGERPRINT", help="Add one back with its tests, e.g. demo-shop/fp-b69492be (repeatable)"
    )

    hist = sub.add_parser("history", help="Bug history from the SQLite database")
    hist.add_argument("--target", help="Only this target")

    sc = sub.add_parser(
        "schedule",
        help="Schedule exploration and regression runs (they start while the web app is running)",
        description="Scheduled runs start at the chosen local times while the web app (exploratest serve, or the desktop launcher) is running.",
    )
    scs = sc.add_subparsers(dest="schedule_command", required=True)
    scs.add_parser("list", help="List the schedules and when each runs next")
    add = scs.add_parser("add", help="Add a schedule")
    add.add_argument("--name", required=True, help="A name for the schedule, e.g. 'Nightly regression'")
    add.add_argument("--run", choices=["explore", "regression"], required=True, help="What to run")
    add.add_argument(
        "--at", action="append", required=True, metavar="HH:MM", help="A 24-hour local time (repeatable, e.g. --at 06:00 --at 18:00)"
    )
    add.add_argument("--days", default="daily", help="daily, weekdays, weekends, or a list such as mon,wed,fri (default: daily)")
    add.add_argument("--target", default="demo-shop", help="Exploration: target profile (default: demo-shop)")
    add.add_argument("--mode", choices=MODES, default="short", help="Exploration: depth (default: short)")
    add.add_argument("--charter", action="append", help="Exploration: only this charter (repeatable)")
    add.add_argument("--decider", choices=["auto", "heuristic", "llm"], default="auto")
    add.add_argument("--seed", type=int, help="Exploration: fixed seed (default: a new seed each run)")
    add.add_argument("--pack", metavar="TARGET", help="Regression: only this target's pack (default: every target's)")
    add.add_argument("--test", action="append", help="Regression: only this test id (repeatable; default: the whole pack)")
    add.add_argument("--paused", action="store_true", help="Add it paused")
    for name, text in (("remove", "Delete a schedule"), ("pause", "Pause a schedule"), ("resume", "Resume a paused schedule")):
        scs.add_parser(name, help=text).add_argument("id", type=int, help="Schedule id, from 'exploratest schedule list'")

    s = sub.add_parser("serve", help="Start the web app at http://127.0.0.1:4500 (and run the schedules)")
    s.add_argument("--port", type=_port, default=4500)

    a = sub.add_parser("app", help="Desktop launcher: start the web app if needed and open it in the browser")
    a.add_argument("--port", type=_port, default=4500)
    a.add_argument(
        "--browser", choices=["default", "chrome"], default=None, help="Defaults to EXPLORATEST_BROWSER, else the system default"
    )
    a.add_argument("--no-open", action="store_true")

    d = sub.add_parser("demo-shop", help="Run the Demo Shop practice target (DEMO_SHOP_BUGS=off for the fixed version)")
    d.add_argument("--port", type=_port, default=4400)
    return p


def run(argv: list[str]) -> int:
    args = parser().parse_args(argv)
    load_dotenv()

    if args.command == "explore":
        from .run import run_exploration

        result = run_exploration(
            target=args.target,
            mode=args.mode,
            charters=args.charter,
            decider=args.decider,
            seed=args.seed,
            out_dir=args.out,
            headed=args.headed,
            harvest=not args.no_harvest,
        )
        print(f"\n━━ {result.summary.charters} charter(s), {result.summary.findings} finding(s) ━━")
        for f in result.findings:
            print(f"  {f.severity:<12} {f.fingerprint}  {f.title}")
        if result.regression_tests:
            existing = len(result.regression_tests) - result.summary.tests_generated
            print(
                f"\nRegression tests: {result.summary.tests_generated} new, {existing} already in the pack, "
                f"and {result.summary.around_tests} new around the bugs (tests/regression/found/)"
            )
        print(f"\nEvidence and results: {args.out}/ (findings.json, run.json, sessions/*/trace.zip, allure-results/)")
        errored = [s for s in result.sessions if s.status == "error"]
        if errored:
            print(
                f"⚠️ {len(errored)} session(s) ended with an error: " + "; ".join(f"{s.charter_id}: {s.error}" for s in errored),
                file=sys.stderr,
            )
        return 1 if args.fail_on_findings and result.findings else 0

    if args.command == "harvest":
        from .harvest import harvest_run_dir

        if not Path(args.run_dir, "run.json").is_file():
            raise ConfigError(f"No run.json in {args.run_dir}. Pass the folder of a finished exploration run with --in.")
        harvested = harvest_run_dir(args.run_dir, ".", log=print)
        for t in harvested.tests:
            print(f"  {'new     ' if t.status == 'created' else 'existing'} {t.file}  {t.title}")
            if t.around:
                print(f"  new      {t.around_file}  {t.around} test(s) around it")
        return 0

    if args.command == "regression":
        from .config import target_of_test
        from .regression import list_regression_tests, run_regression

        ids = args.tests or [t.id for t in list_regression_tests() if not t.quarantined and args.target in (None, target_of_test(t.id))]
        if not ids:
            print("The regression pack is empty: no bugs have been found yet.")
            return 0
        reg = run_regression(ids=ids, out_dir=args.out)
        return 1 if reg.summary.failed else 0

    if args.command == "pack":
        from .harvest import regression_pack_dir
        from .pack import archived_defects, pack_targets, read_manifests, restore_defects

        if args.add:
            for target in dict.fromkeys(i.split("/")[0] for i in args.add):
                try:
                    new = restore_defects(regression_pack_dir("."), target, [i for i in args.add if i.split("/")[0] == target])
                except ValueError as err:
                    raise ConfigError(str(err)) from err
                print(f"{target} pack version {new.version}: {new.summary}")
            return 0
        if args.archived:
            pack = regression_pack_dir(".")
            for a in (a for t in pack_targets(pack) for a in archived_defects(pack, t)):
                print(f"{a.id}  {a.defect.title}  ({a.tests} test(s), from version {a.version})")
            return 0
        manifests = read_manifests(regression_pack_dir("."))
        if not manifests:
            print("There is no regression pack yet: no bugs have been found.")
        for v in (v for m in manifests.values() for v in reversed(m.versions)):
            if v.archive is None:
                print(f"\n{v.target} regression pack")
            print(f"{v.version:<8} {v.created_at}  {v.defects} defect(s), {v.tests} test(s){'  (current)' if v.archive is None else ''}")
            print(f"         {v.summary}")
            for sign, defects in (("+", v.added), ("-", v.retired)):
                for d in defects:
                    print(f"         {sign} {d.fingerprint} {d.title}")
            if v.archive:
                print(f"         archive: {v.archive}")
        return 0

    if args.command == "history":
        from .store import Store, db_path

        bugs = Store(db_path()).bugs(args.target)
        if not bugs:
            print("No bugs recorded yet.")
        for b in bugs:
            state = {"failed": "still present", "passed": "fixed"}.get(b["last_regression_outcome"] or "", "not re-tested")
            print(f"{b['fingerprint']}  {b['severity']:<12} {b['title']}")
            print(
                f"    found {b['times_seen']}x, first {b['first_seen_at']}, last {b['last_seen_at']} · regression test: {b['regression_test'] or '-'} · {state}"
            )
        return 0

    if args.command == "report":
        from .report_site import PAGES
        from .reports import REPORTS, generate

        reports, _ = generate([Path(r) for r in args.runs], Path(args.out), Path("."), os.environ)
        print(f"Index of the QA reports: {Path(args.out, 'index.html').as_posix()}")
        for target, report in reports.items():
            s = report["sources"]
            print(f"{target}: {s['explorations']} exploration run(s) and {s['regressions']} regression run(s)")
            for key, title in REPORTS.items():
                print(f"  {title}: {Path(args.out, target, PAGES[key]).as_posix()}")
        return 0

    if args.command == "schedule":
        return schedule_command(args)

    if args.command == "demo-shop":
        os.environ.setdefault("PORT", str(args.port))
        from .demo_shop import main as shop_main

        shop_main()
        return 0

    from .web import launcher, server

    if args.command == "serve":
        app = server.start_web_app(port=args.port)
        print(f"Exploratest web app: {app.url}  (Ctrl+C to stop)", flush=True)
        app.wait()
        return 0

    # app: the desktop launcher
    if args.port < 1:
        raise ConfigError("--port must be a number from 1 to 65535")
    browser = args.browser or os.environ.get("EXPLORATEST_BROWSER") or "default"
    if browser not in launcher.BROWSERS:
        raise ConfigError(f"--browser must be one of: {', '.join(launcher.BROWSERS)}")
    url = f"http://127.0.0.1:{args.port}"
    state = launcher.probe(url)
    if state == "other":
        raise ConfigError(f"Port {args.port} is used by another program. Close it or start with --port <another port>.")
    if state == "exploratest":
        print(f"Exploratest is already running at {url}")
        if not args.no_open:
            launcher.open_browser(url, browser)
        return 0
    from .browser import browser_available, install_browser

    if not browser_available():
        print("Installing the browser Exploratest needs (one-time download, a few hundred MB)…", flush=True)
        install_browser()
        if not browser_available():
            raise ConfigError(
                'The browser still could not be started after installing it. Run "uv run playwright install chromium" and check its output.'
            )
    app = server.start_web_app(port=args.port)
    print(f"Exploratest web app: {app.url}\nKeep this window open while you use Exploratest. Close it to stop the app.", flush=True)
    if not args.no_open:
        launcher.open_browser(app.url, browser)
    app.wait()
    return 0


def schedule_command(args: argparse.Namespace) -> int:
    from datetime import datetime

    from pydantic import ValidationError

    from .schedules import describe_when, next_run_at, parse_days, parse_spec
    from .store import Store, db_path

    store = Store(db_path())
    cmd = args.schedule_command
    if cmd == "list":
        schedules = store.schedules()
        if not schedules:
            print("No schedules yet. Add one with: exploratest schedule add --help")
        for s in schedules:
            spec = s["spec"]
            nxt = next_run_at(spec, datetime.now()) if spec.enabled else None
            r = spec.run
            what = (
                f"explore {r.target} ({r.mode}{', ' + ', '.join(r.charters) if r.charters else ''})"
                if r.kind == "explore"
                else f"regression ({len(r.tests)} test(s))"
                if r.tests
                else f"regression ({r.target} pack)"
                if r.target
                else "regression (every pack)"
            )
            print(f"{s['id']:>3}  {spec.name}  [{'active' if spec.enabled else 'paused'}]")
            print(
                f"     {what} · {describe_when(spec)} · next: {nxt:%a %d %b %H:%M}"
                if nxt
                else f"     {what} · {describe_when(spec)} · next: -"
            )
            if s["last_run_at"]:
                print(f"     last: {s['last_run_at']} {s['last_status'] or ''} {s['last_run_id'] or ''}".rstrip())
        return 0
    if cmd == "add":
        if args.run == "explore":
            from .config import load_profile

            load_profile(args.target, Path("."), os.environ)  # fails early on an unknown target
            run = {
                "kind": "explore",
                "target": args.target,
                "mode": args.mode,
                "charters": args.charter,
                "decider": args.decider,
                "seed": args.seed,
            }
        else:
            run = {"kind": "regression", "tests": args.test, "target": args.pack}
        try:
            spec = parse_spec({"name": args.name, "enabled": not args.paused, "run": run, "days": parse_days(args.days), "times": args.at})
        except (ValidationError, ValueError) as err:
            msg = "; ".join(e["msg"].removeprefix("Value error, ") for e in err.errors()) if isinstance(err, ValidationError) else str(err)
            raise ConfigError(msg) from None
        schedule_id = store.add_schedule(spec)
        nxt = next_run_at(spec, datetime.now())
        print(
            f"Added schedule {schedule_id}: {spec.name} · {describe_when(spec)}"
            + (f" · next run {nxt:%a %d %b %H:%M}" if nxt and spec.enabled else "")
        )
        print("Scheduled runs start while the web app is running (exploratest serve, or the desktop launcher).")
        return 0
    existing = store.schedule(args.id)
    if existing is None:
        raise ConfigError(f"No schedule with id {args.id}")
    if cmd == "remove":
        store.delete_schedule(args.id)
        print(f"Deleted schedule {args.id}: {existing['spec'].name}")
    else:
        store.update_schedule(args.id, existing["spec"].model_copy(update={"enabled": cmd == "resume"}))
        print(f"{'Resumed' if cmd == 'resume' else 'Paused'} schedule {args.id}: {existing['spec'].name}")
    return 0


def main(argv: list[str] | None = None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # emoji in logs on Windows consoles
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    try:
        code = run(sys.argv[1:] if argv is None else argv)
    except ConfigError as err:
        print(f"Configuration error: {err}", file=sys.stderr)
        code = 2
    except KeyboardInterrupt:
        code = 130
    sys.exit(code)
