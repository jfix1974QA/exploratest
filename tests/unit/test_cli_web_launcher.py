import json
import os
import re
import socket
from datetime import datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from exploratest.allure_results import write_session_result
from exploratest.cli import load_dotenv, parser
from exploratest.config import load_catalog, load_profile, plan_charters
from exploratest.models import Back, Evaluation, Finding, Step
from exploratest.run import new_run_id, prepare_out_dir
from exploratest.session import SessionResult
from exploratest.web.launcher import browser_command, find_chrome, probe
from exploratest.web.server import ExploreRun, RegressionRun, parse_start, safe_join

ROOT = Path(__file__).resolve().parents[2]


def test_run_ids_are_timestamped_and_unique() -> None:
    assert re.fullmatch(r"20261218-090507-[0-9a-f]{4}", new_run_id(datetime(2026, 12, 18, 9, 5, 7)))
    assert new_run_id() != new_run_id()


def test_safe_join_refuses_paths_that_escape_the_folder(tmp_path: Path) -> None:
    assert safe_join(tmp_path, "sessions/x/trace.zip") == (tmp_path / "sessions/x/trace.zip").resolve()
    assert safe_join(tmp_path, "../b/secret.json") is None
    assert safe_join(tmp_path, "/etc/passwd") is None
    assert safe_join(tmp_path, "") is None
    assert safe_join(tmp_path, "meta.json\x00.png") is None  # a null byte would raise on Linux, not return 404
    assert safe_join(tmp_path, "log.txt\r\nX-Injected: 1") is None


def test_start_requests_are_validated() -> None:
    assert isinstance(parse_start({"target": "demo-shop", "mode": "short"}), ExploreRun)  # no kind: exploration
    assert isinstance(
        parse_start({"kind": "regression", "tests": ["found/demo-shop/test_fp_1a2b3c4d.py::test_fp_1a2b3c4d"]}), RegressionRun
    )
    for bad in [
        {"target": "demo-shop", "mode": "huge"},
        {"target": "../etc", "mode": "short"},
        {"kind": "regression", "tests": []},
        {"kind": "regression", "tests": ["../../evil.py::test_x"]},
        {"kind": "regression", "tests": ["--alluredir=/tmp"]},
        {"target": "demo-shop", "mode": "short", "seed": -1},
    ]:
        with pytest.raises(ValidationError):
            parse_start(bad)


def test_out_dir_is_only_replaced_when_it_is_an_earlier_run(tmp_path: Path) -> None:
    (tmp_path / "keep").mkdir()
    (tmp_path / "keep" / "important.txt").write_text("keep me")
    with pytest.raises(Exception, match="refusing to overwrite"):
        prepare_out_dir(tmp_path / "keep")
    assert (tmp_path / "keep" / "important.txt").exists()
    (tmp_path / "old").mkdir()
    (tmp_path / "old" / "run.json").write_text("{}")
    prepare_out_dir(tmp_path / "old")
    assert list((tmp_path / "old").iterdir()) == []


def test_dotenv_loads_values_without_overriding_the_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("# comment\nXT_A=one\nexport XT_B='two'\nXT_C=\nXT_D=from-file\n", encoding="utf-8")
    monkeypatch.setenv("XT_D", "from-env")
    for k in ("XT_A", "XT_B", "XT_C"):
        monkeypatch.delenv(k, raising=False)
    load_dotenv(env_file)
    assert (os.environ["XT_A"], os.environ["XT_B"], os.environ.get("XT_C"), os.environ["XT_D"]) == ("one", "two", None, "from-env")


def test_cli_validates_its_options() -> None:
    p = parser()
    assert p.parse_args(["explore", "--mode", "full", "--seed", "5"]).seed == 5
    for bad in (["explore", "--mode", "huge"], ["explore", "--decider", "magic"], ["serve", "--port", "70000"], ["nope"]):
        with pytest.raises(SystemExit):
            p.parse_args(bad)


def test_launcher_opens_chrome_when_found_and_refuses_non_web_urls() -> None:
    chrome = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    assert find_chrome("win32", {"ProgramFiles": r"C:\Program Files"}, lambda p: p == chrome) == chrome
    assert find_chrome("win32", {}, lambda p: True) is None
    assert browser_command("http://127.0.0.1:4500", "win32", chrome) == [chrome, "http://127.0.0.1:4500"]
    assert browser_command("http://127.0.0.1:4500", "win32") == ["rundll32", "url.dll,FileProtocolHandler", "http://127.0.0.1:4500"]
    assert browser_command("http://x", "darwin") == ["open", "http://x"]
    with pytest.raises(ValueError):
        browser_command("file:///etc/passwd", "linux")


def test_probe_sees_a_free_port() -> None:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    assert probe(f"http://127.0.0.1:{port}") == "free"


def test_exploration_sessions_become_allure_results(tmp_path: Path) -> None:
    charter = next(
        c for c in plan_charters(load_catalog(ROOT)[0], load_profile("demo-shop", ROOT, {}), "full") if c.id == "landmark-navigation"
    )
    shot = tmp_path / "sessions" / "x" / "shot.png"
    shot.parent.mkdir(parents=True)
    shot.write_bytes(b"\x89PNG")
    s = Step(
        index=1,
        action=Back(reason="r", expected="The previous page is shown"),
        code="page.go_back()",
        url_before="http://a/",
        url_after="http://a/",
        opportunity="go back after the cart changed",
        evaluation=Evaluation(verdict="unexpected", actual="Broken", reason="checks reported it", by="rules"),
    )
    f = Finding(oracle="broken-links", rule="404", severity="sev-medium", title="Broken", detail="d", url="http://a/x", fingerprint="fp-1a2b3c4d",
                charter_id=charter.id, steps=[s], screenshot="sessions/x/shot.png")  # fmt: skip
    session = SessionResult(
        charter_id=charter.id,
        decider="heuristic",
        status="completed",
        steps=[s],
        findings=[f],
        duration_ms=1000,
        started_at_ms=1,
        trace="none.zip",
        har="h",
        log="sessions/x/session.log",
    )
    (tmp_path / "sessions" / "x" / "session.log").write_text("step 1 analyse ...", encoding="utf-8")
    write_session_result(tmp_path / "allure", tmp_path, "demo-shop", charter, session, "bargain-hunter")
    [result_file] = (tmp_path / "allure").glob("*-result.json")
    result = json.loads(result_file.read_text(encoding="utf-8"))
    assert result["status"] == "failed" and result["fullName"] == "exploration.demo-shop.landmark-navigation"
    # each step is one turn of the loop: analyse, generate, execute, evaluate, record
    [turn] = result["steps"]
    assert turn["status"] == "failed" and turn["name"] == "1. page.go_back()"
    stages = [(st["name"], st["status"]) for st in turn["steps"]]
    assert stages == [
        ("Analyse", "passed"),
        ("Generate test action", "passed"),
        ("Playwright executes", "passed"),
        ("Evaluate results", "failed"),
        ("Record findings", "failed"),
    ]
    assert {"name": "expected", "value": "The previous page is shown"} in turn["parameters"]
    [bug] = turn["steps"][4]["steps"]
    assert bug["attachments"][0]["type"] == "image/png"
    assert [a["name"] for a in result["attachments"]] == ["Session log (stage by stage)"]  # no trace file in this test
    assert {"name": "severity", "value": "normal"} in result["labels"]


def test_probe_tells_exploratest_from_other_programs(tmp_path: Path) -> None:
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread

    from exploratest.web.server import start_web_app

    app = start_web_app(port=0, root=ROOT, runs_dir=tmp_path / "runs", env={"EXPLORATEST_DB": str(tmp_path / "x.db")})
    try:
        assert probe(app.url) == "exploratest"
    finally:
        app.close()

    class Other(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"<html>not exploratest</html>")

        def log_message(self, *args: object) -> None:
            pass

    other = ThreadingHTTPServer(("127.0.0.1", 0), Other)
    Thread(target=other.serve_forever, daemon=True).start()
    try:
        assert probe(f"http://127.0.0.1:{other.server_address[1]}") == "other"
    finally:
        other.shutdown()
        other.server_close()
