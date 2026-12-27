"""Resetting a local copy's sample data: only ever on this computer, and never silently failing."""

from __future__ import annotations

import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from exploratest.config import Profile, load_profile
from exploratest.local_reset import ResetError, reset_local_data

ROOT = Path(__file__).resolve().parents[2]


class Site(HTTPServer):
    status = 204
    location = ""
    asked: list[str]


class Handler(BaseHTTPRequestHandler):
    server: Site

    def answer(self) -> None:
        self.server.asked.append(f"{self.command} {self.path}")
        self.send_response(self.server.status)
        if self.server.location:
            self.send_header("Location", self.server.location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_GET = do_POST = answer

    def log_message(self, *args: object) -> None: ...


@pytest.fixture
def site() -> Iterator[Site]:
    server = Site(("127.0.0.1", 0), Handler)
    server.asked = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def bank(site: Site) -> Profile:
    return load_profile("parabank", ROOT, {"PARABANK_BASE_URL": f"http://127.0.0.1:{site.server_address[1]}"})


def test_resets_a_copy_on_this_computer(site: Site) -> None:
    assert reset_local_data(bank(site), {}) is True
    assert site.asked == ["POST /parabank/services/bank/initializeDB"]


def test_never_contacts_a_site_on_another_computer(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*args: object, **kwargs: object) -> None:
        raise AssertionError("a request was prepared")

    monkeypatch.setattr("urllib.request.build_opener", refuse)
    public = load_profile("parabank", ROOT, {})
    assert public.local_reset and public.base_url == "https://parabank.parasoft.com"
    assert reset_local_data(public, {}) is False
    for host in ("localhost.example.com", "127.0.0.1.example.com", "192.168.1.20"):
        assert reset_local_data(public.model_copy(update={"base_url": f"http://{host}"}), {}) is False


def test_can_be_switched_off_and_needs_a_path_in_the_profile(site: Site) -> None:
    assert reset_local_data(bank(site), {"EXPLORATEST_LOCAL_RESET": "off"}) is False
    assert reset_local_data(bank(site).model_copy(update={"local_reset": None}), {}) is False
    assert site.asked == []


def test_a_failed_reset_is_reported_and_a_redirect_is_not_followed(site: Site) -> None:
    site.status = 500
    with pytest.raises(ResetError, match="could not be reset"):
        reset_local_data(bank(site), {})
    site.status, site.location = 302, "/elsewhere"
    with pytest.raises(ResetError):
        reset_local_data(bank(site), {})
    assert not any("elsewhere" in a for a in site.asked)
