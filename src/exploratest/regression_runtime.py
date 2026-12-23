"""
Runtime for the regression tests Exploratest generates from bugs. A test replays the steps that revealed a bug
with the oracle that found it watching, and fails if the same bug (same fingerprint) shows up again: it fails while
the bug is present, passes once it is fixed, and keeps it fixed. The oracle checks after every step, as it does while
exploring: a later step can hide a problem, or leave the page that showed it.
"""

from __future__ import annotations

import atexit
import os
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, cast

import allure
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, sync_playwright
from pydantic import BaseModel

from .browser import launch_browser
from .browser_agent import RequestTracker, authenticate, host_checker, install_host_guard, path_blocker
from .config import load_profile
from .local_reset import reset_local_data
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


def settle(page: Page, requests: RequestTracker) -> None:
    """
    Waits for the page to finish loading. Playwright's sync API delivers browser events (script errors, responses)
    only while it is called, so this also hands the oracle everything that happened during the last step.
    """
    try:
        page.wait_for_load_state("load", timeout=15_000)
    except PlaywrightError:
        pass
    requests.wait()


_FINDERS = {"locator", "get_by_role"}
_STEPS = {"goto", "go_back", "reload", "click", "dblclick", "fill", "select_option"}


class _Watched:
    """A page, or an element on it, that runs the checks after each step a generated test takes (see STEP_GRAMMAR in harvest.py)."""

    def __init__(self, target: Any, after_step: Callable[[], None]) -> None:
        self._target, self._after_step = target, after_step

    def __getattr__(self, name: str) -> Any:
        value = getattr(self._target, name)
        if name in _FINDERS:
            return lambda *args, **kwargs: _Watched(value(*args, **kwargs), self._after_step)
        if name not in _STEPS:
            return value

        def step(*args: Any, **kwargs: Any) -> Any:
            result = value(*args, **kwargs)
            self._after_step()
            return result

        return step


def _watched(page: Page, check: Callable[[], None]) -> Page:
    def after_step() -> None:
        try:
            check()
        except PlaywrightError as err:  # not a step the page does not offer, which would skip a test around a bug
            raise RuntimeError(f"The checks could not run after a step: {str(err).splitlines()[0]}") from err

    return cast(Page, _Watched(page, after_step))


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
    if missing := profile.missing_secrets(env):
        import pytest

        pytest.skip(f"Set {' and '.join(missing)} to run regression tests against {profile.name}")

    with sync_playwright() as pw:
        browser = launch_browser(pw)
        context = browser.new_context(base_url=profile.base_url)
        install_host_guard(context, host_checker(profile.allowed_hosts), [], path_blocker(profile.blocked_paths))
        page = context.new_page()
        try:
            reset_local_data(profile, env)
            authenticate(page, profile, env)
            ctx = OracleContext(page=page, is_allowed_host=host_checker(profile.allowed_hosts))
            [oracle] = create_oracles([bug.oracle])
            oracle.attach(ctx)
            requests = RequestTracker(page, ctx.is_allowed_host)
            seen: list[Detection] = []

            def check() -> None:
                settle(page, requests)
                seen.extend(oracle.check(ctx))

            with allure.step(f"Open {bug.start}"):
                page.goto(bug.start)
                check()
            with allure.step("Replay the steps that revealed the bug"):
                yield _watched(page, check)
            with allure.step(f"Check with the {bug.oracle} oracle that the bug is gone"):
                check()
                allure.attach(page.screenshot(full_page=True), name="Page after the replay", attachment_type=allure.attachment_type.PNG)
            again = [d for d in seen if fingerprint_of(d) == bug.fingerprint]
            details = "\n\n".join(f"{d.title}\n{d.detail}" for d in again)
            assert not again, f"Bug {bug.fingerprint} is still present: {bug.title}\n\n{details}"
        finally:
            context.close()
            browser.close()


AROUND_TIMEOUT_MS = 5_000
"""How long a step around a bug waits for its element: a variant the page does not offer is skipped, not waited for."""


@contextmanager
def around_replay(bug: Bug, description: str, watch: str = "bug") -> Iterator[Page]:
    """
    Opens the page the bug was found from and yields it for a variant of the steps that revealed the bug. Fails if the
    watched checks report any problem: the bug's own check (watch="bug"), or every check of the target (watch="all").
    A step the page does not offer skips the test: the variant does not apply, which is not a pass. A problem seen
    before that step still fails it.
    """
    import pytest

    allure.dynamic.title(f"[{bug.fingerprint}] Around: {description}")
    allure.dynamic.severity(_ALLURE_SEVERITY[bug.severity])
    allure.dynamic.parent_suite("Regression pack")
    allure.dynamic.suite(bug.target)
    allure.dynamic.sub_suite(f"Around {bug.fingerprint}")
    allure.dynamic.feature(bug.oracle)
    allure.dynamic.story(bug.charter)
    allure.dynamic.tag("around", bug.target, bug.severity, bug.oracle)
    allure.dynamic.description(f"Around bug {bug.fingerprint} ({bug.title}): {description}. Fails if a problem shows up.")

    env = _env_for(bug.target)
    profile = load_profile(bug.target, project_root(), env)
    if missing := profile.missing_secrets(env):
        pytest.skip(f"Set {' and '.join(missing)} to run regression tests against {profile.name}")

    with sync_playwright() as pw:
        browser = launch_browser(pw)
        context = browser.new_context(base_url=profile.base_url)
        install_host_guard(context, host_checker(profile.allowed_hosts), [], path_blocker(profile.blocked_paths))
        page = context.new_page()
        skip: str | None = None
        try:
            reset_local_data(profile, env)
            authenticate(page, profile, env)
            page.set_default_timeout(AROUND_TIMEOUT_MS)
            ctx = OracleContext(page=page, is_allowed_host=host_checker(profile.allowed_hosts))
            oracles = create_oracles(profile.oracles if watch == "all" else [bug.oracle])
            for o in oracles:
                o.attach(ctx)
            requests = RequestTracker(page, ctx.is_allowed_host)
            seen: list[Detection] = []

            def check() -> None:
                settle(page, requests)
                for o in oracles:
                    seen.extend(o.check(ctx))

            with allure.step(f"Open {bug.start}"):
                page.goto(bug.start)
                check()
            with allure.step(description):
                try:
                    yield _watched(page, check)
                except PlaywrightError as err:
                    skip = f"Not applicable: the page did not offer a step of this variant ({str(err).splitlines()[0][:160]})"
            if skip is None or seen:
                with allure.step(f"Check with {'every check' if watch == 'all' else f'the {bug.oracle} check'} that no problem shows up"):
                    check()
                    allure.attach(page.screenshot(full_page=True), name="Page after the steps", attachment_type=allure.attachment_type.PNG)
                unique = {fingerprint_of(d): d for d in seen}
                details = "\n\n".join(f"[{fp}] {d.title}\n{d.detail}" for fp, d in unique.items())
                assert not unique, f"Around bug {bug.fingerprint} ({description}): {len(unique)} problem(s)\n\n{details}"
        finally:
            context.close()
            browser.close()
        if skip:
            pytest.skip(skip)
