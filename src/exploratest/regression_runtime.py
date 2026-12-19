"""
Runtime for the regression tests Exploratest generates from bugs. A test replays the steps that revealed a bug
with the oracle that found it watching, and fails if the same bug (same fingerprint) shows up again: it fails while
the bug is present, passes once it is fixed, and keeps it fixed.
"""

from __future__ import annotations

import atexit
import os
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import allure
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, sync_playwright
from pydantic import BaseModel

from .browser import launch_browser
from .browser_agent import authenticate, host_checker, install_host_guard
from .config import load_profile
from .models import Detection, Severity, fingerprint_of
from .oracles import OracleContext, create_oracles

_ALLURE_SEVERITY = {
    "sev-critical": allure.severity_level.BLOCKER,
    "sev-high": allure.severity_level.CRITICAL,
    "sev-medium": allure.severity_level.NORMAL,
    "sev-low": allure.severity_level.MINOR,
}


class Bug(BaseModel):
    fingerprint: str
    title: str
    target: str
    oracle: str
    rule: str
    severity: Severity
    start: str
    """Page the exploration session started on, relative to the target's base URL."""
    charter: str
    run: str = ""
    found_at: str = ""


def project_root() -> Path:
    """Where targets/ lives: EXPLORATEST_ROOT, else the current folder."""
    return Path(os.environ.get("EXPLORATEST_ROOT") or ".").resolve()


_shop_lock = threading.Lock()
_shop_url: str | None = None


def _demo_shop_url() -> str:
    """
    A Demo Shop for this test process. Regression tests guard fixes, so it runs the fixed shop unless
    DEMO_SHOP_BUGS=on (then the tests for its planted bugs fail).
    """
    global _shop_url
    with _shop_lock:
        if _shop_url is None:
            from .demo_shop import start_demo_shop

            shop = start_demo_shop(bugs=os.environ.get("DEMO_SHOP_BUGS") == "on")
            atexit.register(shop.shutdown)
            _shop_url = shop.url
        return _shop_url


def _env_for(target: str) -> dict[str, str]:
    env = dict(os.environ)
    if target == "demo-shop" and not env.get("EXPLORATEST_BASE_URL"):
        env["EXPLORATEST_BASE_URL"] = _demo_shop_url()
    return env


def settle(page: Page) -> None:
    """
    Waits for the page to finish loading. Playwright's sync API delivers browser events (script errors, responses)
    only while it is called, so this also hands the oracle everything that happened during the last step.
    """
    try:
        page.wait_for_load_state("load", timeout=15_000)
    except PlaywrightError:
        pass


@contextmanager
def bug_replay(bug: Bug) -> Iterator[Page]:
    """
    Opens the page the bug was found from, with the bug's oracle watching, and yields it for the replay.
    After the replay, asserts that the bug did not show up again.
    """
    allure.dynamic.title(f"[{bug.fingerprint}] {bug.title}")
    allure.dynamic.severity(_ALLURE_SEVERITY[bug.severity])
    allure.dynamic.parent_suite("Regression pack")
    allure.dynamic.suite(bug.target)
    allure.dynamic.feature(bug.oracle)
    allure.dynamic.story(bug.charter)
    allure.dynamic.tag("bug", bug.target, bug.severity, bug.oracle)
    allure.dynamic.description(f"Found by the {bug.oracle} check during charter {bug.charter}. Fails while the bug is present.")

    env = _env_for(bug.target)
    profile = load_profile(bug.target, project_root(), env)
    if profile.auth.type == "storefront_password" and not env.get(profile.auth.password_env):
        import pytest

        pytest.skip(f"Set {profile.auth.password_env} to run regression tests against {profile.name}")

    with sync_playwright() as pw:
        browser = launch_browser(pw)
        context = browser.new_context(base_url=profile.base_url)
        install_host_guard(context, host_checker(profile.allowed_hosts), [])
        page = context.new_page()
        try:
            authenticate(page, profile, env)
            ctx = OracleContext(page=page, is_allowed_host=host_checker(profile.allowed_hosts))
            [oracle] = create_oracles([bug.oracle])
            oracle.attach(ctx)
            seen: list[Detection] = []
            with allure.step(f"Open {bug.start}"):
                page.goto(bug.start)
                settle(page)
                seen += oracle.check(ctx)
            with allure.step("Replay the steps that revealed the bug"):
                yield page
            with allure.step(f"Check with the {bug.oracle} oracle that the bug is gone"):
                settle(page)
                seen += oracle.check(ctx)
                allure.attach(page.screenshot(full_page=True), name="Page after the replay", attachment_type=allure.attachment_type.PNG)
            again = [d for d in seen if fingerprint_of(d) == bug.fingerprint]
            details = "\n\n".join(f"{d.title}\n{d.detail}" for d in again)
            assert not again, f"Bug {bug.fingerprint} is still present: {bug.title}\n\n{details}"
        finally:
            context.close()
            browser.close()
