"""Launching Playwright's Chromium, with a clear message (and an automatic install) when it is missing."""

from __future__ import annotations

import re
import subprocess
import sys
from typing import Any

from playwright.sync_api import Browser, Playwright, sync_playwright
from playwright.sync_api import Error as PlaywrightError

from .config import ConfigError

INSTALL_COMMAND = [sys.executable, "-m", "playwright", "install", "chromium"]


class BrowserMissingError(ConfigError):
    def __init__(self) -> None:
        super().__init__(
            "Playwright's Chromium browser is not installed for this version of Playwright. "
            'Run "uv run playwright install chromium" in the Exploratest folder, then try again. '
            "(The Exploratest desktop launcher installs it automatically.)"
        )


def is_browser_missing(err: BaseException) -> bool:
    return bool(re.search(r"Executable doesn't exist|browserType\.launch: .*(not found|Please run the following command)", str(err), re.I))


def launch_browser(pw: Playwright, **options: Any) -> Browser:
    """Launches Chromium, turning Playwright's "executable doesn't exist" error into a clear one with the fix."""
    try:
        return pw.chromium.launch(**options)
    except PlaywrightError as err:
        if is_browser_missing(err):
            raise BrowserMissingError() from None
        raise


def browser_available() -> bool:
    """True when the browser Exploratest needs can be launched."""
    with sync_playwright() as pw:
        try:
            launch_browser(pw).close()
            return True
        except BrowserMissingError:
            return False


def install_browser() -> None:
    """Installs Playwright's Chromium (one-time download), showing its progress in this window."""
    code = subprocess.call(INSTALL_COMMAND)
    if code != 0:
        raise ConfigError(f'"{" ".join(INSTALL_COMMAND[1:])}" failed with exit code {code}')
