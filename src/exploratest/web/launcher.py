"""Desktop launcher helpers: open the app in a browser (Chrome when asked), and check what is on the port."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from pathlib import PureWindowsPath
from typing import Literal
from urllib.parse import urlsplit

BROWSERS = ("default", "chrome")
PortState = Literal["exploratest", "other", "free"]


def find_chrome(
    platform: str = sys.platform, env: Mapping[str, str] | None = None, exists: Callable[[str], bool] = os.path.isfile
) -> str | None:
    """Where Google Chrome is installed, or None when it is not found."""
    env = os.environ if env is None else env
    if platform == "win32":
        bases = [env.get("ProgramFiles"), env.get("ProgramFiles(x86)"), env.get("LOCALAPPDATA")]
        candidates = [str(PureWindowsPath(b, "Google", "Chrome", "Application", "chrome.exe")) for b in bases if b]
    elif platform == "darwin":
        candidates = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    else:
        candidates = ["/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/opt/google/chrome/chrome"]
    return next((c for c in candidates if exists(c)), None)


def browser_command(url: str, platform: str = sys.platform, chrome_path: str | None = None) -> list[str]:
    """The command that opens a URL: in Chrome when asked for and found, otherwise in the default browser."""
    if not url.startswith(("http://", "https://")):
        raise ValueError(f"Refusing to open non-web URL: {url}")
    if chrome_path:
        return [chrome_path, url]
    if platform == "win32":
        return ["rundll32", "url.dll,FileProtocolHandler", url]
    if platform == "darwin":
        return ["open", url]
    return ["xdg-open", url]


def open_browser(url: str, browser: str = "default") -> None:
    chrome = find_chrome() if browser == "chrome" else None
    if browser == "chrome" and not chrome:
        print("Google Chrome was not found, so Exploratest opens in your default browser.")
    try:
        subprocess.Popen(
            browser_command(url, sys.platform, chrome), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True
        )
    except OSError:
        print(f"Open {url} in your browser.")


def port_free(host: str, port: int) -> bool:
    """True when nothing listens on the port (binding it succeeds). Faster than a refused connection on Windows."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((host, port))
        except OSError:
            return False
    return True


def probe(url: str, timeout: float = 3) -> PortState:
    """Is Exploratest already serving at this URL, is something else there, or is the port free?"""
    parts = urlsplit(url)
    if parts.hostname and parts.port and port_free(parts.hostname, parts.port):
        return "free"
    try:
        with urllib.request.urlopen(f"{url}/api/targets", timeout=timeout) as res:  # noqa: S310 - fixed http://127.0.0.1 URL
            body = json.loads(res.read())
    except urllib.error.HTTPError:
        return "other"
    except urllib.error.URLError as err:
        return "free" if isinstance(err.reason, ConnectionRefusedError) else "other"
    except (OSError, ValueError):
        return "other"
    return "exploratest" if isinstance(body, list) and all(isinstance(t, dict) and "id" in t for t in body) else "other"
