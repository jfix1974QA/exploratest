"""
Puts a target's sample data back before each session and each regression test, so that what one of them did cannot
affect the next. Only for a copy of the target on this computer: a shared site is never reset.
"""

from __future__ import annotations

import urllib.request
from collections.abc import Mapping
from http.client import HTTPException
from typing import Any
from urllib.parse import urljoin, urlsplit

from .config import Profile

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
SWITCH = "EXPLORATEST_LOCAL_RESET"
"""Set to "off" to keep the local copy's data, for example customers you registered yourself."""
TIMEOUT = 30


class ResetError(Exception):
    """The local copy did not reset its data, so results could not be trusted."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        """Never followed: it could lead to another computer."""


def reset_local_data(profile: Profile, env: Mapping[str, str]) -> bool:
    """Resets the target's data when it runs on this computer and its profile says how. Returns whether it did."""
    if not profile.local_reset or urlsplit(profile.base_url).hostname not in LOCAL_HOSTS or env.get(SWITCH, "").lower() == "off":
        return False
    url = urljoin(profile.base_url, profile.local_reset)
    opener = urllib.request.build_opener(_NoRedirect, urllib.request.ProxyHandler({}))
    try:
        with opener.open(urllib.request.Request(url, data=b"", method="POST"), timeout=TIMEOUT):  # noqa: S310 - this computer, over http(s)
            return True
    except (OSError, HTTPException) as err:  # URLError and HTTPError are OSErrors
        raise ResetError(f"The local copy of {profile.name} could not be reset ({err}). Is it running at {profile.base_url}?") from err
