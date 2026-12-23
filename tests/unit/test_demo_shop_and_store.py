import http.client
import json
import urllib.parse
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace

import pytest

from exploratest.demo_shop import DemoShopServer, start_demo_shop
from exploratest.store import Store


@pytest.fixture(params=[True, False], ids=["bugs-on", "bugs-off"])
def shop(request: pytest.FixtureRequest) -> Iterator[DemoShopServer]:
    server = start_demo_shop(bugs=request.param)
    yield server
    server.shutdown()
    server.server_close()


def connect(shop: DemoShopServer) -> http.client.HTTPConnection:
    return http.client.HTTPConnection("127.0.0.1", shop.server_address[1], timeout=5)


def call(conn: http.client.HTTPConnection, method: str, path: str, form: dict | None = None, cookie: str = "") -> tuple[int, str, str]:
    body = urllib.parse.urlencode(form) if form else None
    headers = {"content-type": "application/x-www-form-urlencoded"} if form else {}
    if cookie:
        headers["cookie"] = cookie
    conn.request(method, path, body=body, headers=headers)
    res = conn.getresponse()
    text = res.read().decode("utf-8")
    set_cookie = res.getheader("set-cookie") or ""
    return res.status, text, set_cookie.split(";")[0] or cookie


def test_planted_bugs_are_there_only_when_switched_on(shop: DemoShopServer) -> None:
    conn = connect(shop)
    _, _, cookie = call(conn, "GET", "/")
    assert call(conn, "GET", "/shipping", cookie=cookie)[0] == (404 if shop.bugs else 200)  # B5
    assert ("team.render()" in call(conn, "GET", "/about", cookie=cookie)[1]) is shop.bugs  # B3
    assert ('<label for="nl-email">' in call(conn, "GET", "/", cookie=cookie)[1]) is not shop.bugs  # B4
    assert call(conn, "POST", "/cart/add", {"handle": "linen-apron", "quantity": "1"}, cookie)[0] == 303
    assert call(conn, "POST", "/cart/update", {"handle": "linen-apron", "quantity": "11"}, cookie)[0] == (500 if shop.bugs else 400)  # B2
    call(conn, "POST", "/cart/discount", {"code": "save10"}, cookie)
    call(conn, "POST", "/cart/update", {"handle": "linen-apron", "quantity": "0"}, cookie)
    cart = json.loads(call(conn, "GET", "/cart.js", cookie=cookie)[1])
    assert cart["item_count"] == 0
    assert cart["total_price"] == (-1000 if shop.bugs else 0)  # B1


def test_a_post_body_never_leaks_into_the_next_request_on_the_same_connection(shop: DemoShopServer) -> None:
    conn = connect(shop)
    _, _, cookie = call(conn, "GET", "/")
    assert call(conn, "POST", "/newsletter", {"email": "a@b.test"}, cookie)[0] == 200
    assert call(conn, "GET", "/", cookie=cookie)[0] == 200  # was 501 when the body was left unread


def test_store_keeps_each_bugs_history(tmp_path: Path) -> None:
    store = Store(tmp_path / "x.db")
    finding = SimpleNamespace(
        fingerprint="fp-1a2b3c4d",
        oracle="broken-links",
        rule="404",
        severity="sev-medium",
        title="Broken",
        url="u",
        charter_id="c",
        deterministic=True,
        occurrences=1,
    )

    def run(i: int) -> SimpleNamespace:
        return SimpleNamespace(
            target="demo-shop", mode="short", decider="heuristic", seed=1, started_at=f"2026-01-0{i}", finished_at=f"2026-01-0{i}",
            summary=SimpleNamespace(charters=1, findings=1, tests_generated=1),
            findings=[finding], sessions=[], regression_tests=[SimpleNamespace(fingerprint="fp-1a2b3c4d", file="found/demo-shop/test_fp_1a2b3c4d.py")],
        )  # fmt: skip

    store.record_exploration("r1", run(1), tmp_path)
    store.record_exploration("r2", run(2), tmp_path)
    [bug] = store.bugs()
    assert (bug["times_seen"], bug["first_seen_run"], bug["last_seen_run"]) == (2, "r1", "r2")
    assert bug["regression_test"] == "found/demo-shop/test_fp_1a2b3c4d.py"

    test = SimpleNamespace(
        id="found/demo-shop/test_fp_1a2b3c4d.py::test_fp_1a2b3c4d",
        fingerprint="fp-1a2b3c4d",
        title="t",
        outcome="passed",
        duration_ms=5,
        error=None,
    )
    store.record_regression("r3", SimpleNamespace(summary=SimpleNamespace(total=1, passed=1, failed=0), tests=[test]), "2026-01-03")
    assert store.bug("fp-1a2b3c4d")["last_regression_outcome"] == "passed"  # type: ignore[index]
    assert [e["event"] for e in store.bug_timeline("fp-1a2b3c4d")] == ["found", "found", "regression"]
