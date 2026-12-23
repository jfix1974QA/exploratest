"""
What the agent sees and does in the browser: observing the page, executing actions, and the safety guard
that keeps it on the target's allowed hosts.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable, Mapping
from urllib.parse import unquote, urljoin, urlsplit

from playwright.sync_api import BrowserContext, Frame, Page, Request, Route
from playwright.sync_api import Error as PlaywrightError

from .config import FormLoginAuth, Profile, StorefrontPasswordAuth
from .models import Action, Back, Click, Done, Fill, Goto, Observation, PageElement, Step

CAPTCHA_TEXT = re.compile(r"verify (that )?you are (a )?human|complete the captcha", re.I)
ACTION_TIMEOUT = 5_000
LOAD_TIMEOUT = 15_000

# Runs in the page. Lists visible interactive elements with roles, accessible names and form membership,
# and tags each with data-xt-ref so actions can target it.
_OBSERVE_JS = r"""
() => {
  const forms = Array.from(document.forms);
  document.querySelectorAll('[data-xt-ref]').forEach((el) => el.removeAttribute('data-xt-ref')); // from an earlier look at this page
  let nodes = Array.from(document.querySelectorAll('a[href], button, input:not([type=hidden]), select, textarea'));
  // An open dialog (a cart drawer, a consent box) can cover the page. Then only what is inside it can be used.
  const inView = (el) => {
    const r = el.getBoundingClientRect();
    const x = r.left + r.width / 2, y = r.top + r.height / 2;
    return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== 'hidden' && x >= 0 && y >= 0 && x < innerWidth && y < innerHeight ? [x, y] : null;
  };
  const covered = (el) => {
    const hit = document.elementFromPoint(...inView(el));
    return !!hit && !el.contains(hit) && !hit.contains(el) && !Array.from(el.labels ?? []).some((l) => l.contains(hit));
  };
  const dialogs = Array.from(document.querySelectorAll('dialog[open], [role=dialog], [role=alertdialog], [aria-modal=true]')).filter(inView);
  for (const dialog of dialogs.reverse()) {
    const outside = nodes.filter((el) => !dialog.contains(el) && inView(el));
    if (outside.length && outside.filter(covered).length > outside.length / 2) {
      nodes = nodes.filter((el) => dialog.contains(el));
      break;
    }
  }
  const out = [];
  const text = (s) => (s ?? '').replace(/\s+/g, ' ').trim();
  const cssEscape = (s) => (window.CSS && CSS.escape ? CSS.escape(s) : s.replace(/[^\w-]/g, '\\$&'));
  for (const el of nodes) {
    const rect = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    if (rect.width === 0 || rect.height === 0 || style.visibility === 'hidden' || style.display === 'none') continue;
    if (el.checkVisibility && !el.checkVisibility()) continue; // inside something closed, such as a <details> search panel
    if (el.disabled) continue;
    const tag = el.tagName.toLowerCase();
    const type = tag === 'input' ? (el.type || 'text').toLowerCase() : null;
    let role;
    if (tag === 'a') role = 'link';
    else if (tag === 'button' || type === 'submit' || type === 'button' || type === 'reset' || type === 'image') role = 'button';
    else if (tag === 'select') role = 'combobox';
    else if (type === 'checkbox') role = 'checkbox';
    else if (type === 'radio') role = 'radio';
    else if (type === 'number') role = 'spinbutton';
    else role = 'textbox';
    const labels = el.labels;
    const labelled = el.getAttribute('aria-labelledby');
    const name =
      text(el.getAttribute('aria-label')) ||
      (labelled ? text(labelled.split(/\s+/).map((id) => document.getElementById(id)?.textContent).join(' ')) : '') ||
      (labels && labels.length ? text(Array.from(labels).map((l) => l.textContent).join(' ')) : '') ||
      (role === 'link' || role === 'button' ? text(el.textContent) || text(el.value) : '') ||
      text(el.getAttribute('title')) ||
      text(el.getAttribute('placeholder'));
    // A field with no accessible name is still described by its code name ("payee.zipCode" is "payee zip code")
    const hint = role === 'textbox' || role === 'spinbutton' || role === 'combobox'
      ? text((el.getAttribute('name') || el.getAttribute('id') || '').replace(/([a-z])([A-Z])/g, '$1 $2').replace(/[._[\]-]+/g, ' ')).toLowerCase() : '';
    const ref = out.length + 1;
    el.setAttribute('data-xt-ref', String(ref));
    const nav = el.closest('nav[aria-label]');
    const region = el.closest('main, [role=main], header, footer, aside');
    const regionTag = region ? region.tagName.toLowerCase() : null;
    const landmark = nav
      ? { role: 'navigation', name: text(nav.getAttribute('aria-label')) }
      : region && (region.getAttribute('role') === 'main' || regionTag === 'main')
        ? { role: 'main' }
        : regionTag === 'header' ? { role: 'banner' }
        : regionTag === 'footer' ? { role: 'contentinfo' }
        : regionTag === 'aside' ? { role: 'complementary' }
        : null;
    const formEl = el.form ?? el.closest('form');
    const id = el.getAttribute('id');
    const nameAttr = el.getAttribute('name');
    const formIndex = formEl ? forms.indexOf(formEl) : -1;
    const css = id
      ? `#${cssEscape(id)}`
      : nameAttr && formIndex >= 0
        ? `form >> nth=${formIndex} >> ${tag}[name="${nameAttr.replace(/"/g, '\\"')}"]`
        : `${tag} >> nth=${Array.from(document.querySelectorAll(tag)).indexOf(el)}`;
    const num = (a) => (type === 'number' && el.getAttribute(a) !== null && el.getAttribute(a) !== '' ? Number(el.getAttribute(a)) : null);
    out.push({
      ref,
      role,
      name,
      form: formIndex,
      inputType: type,
      value: tag === 'input' || tag === 'textarea' || tag === 'select' ? el.value : null,
      min: num('min'),
      max: num('max'),
      href: tag === 'a' ? el.href : null,
      submits: role === 'button' && formIndex >= 0 && (tag === 'button' ? (el.type || 'submit') === 'submit' : type === 'submit' || type === 'image'
        // a form sent by script: its only button is <input type="button">
        || (type === 'button' && formEl.querySelectorAll('button, input[type=submit], input[type=image], input[type=button]').length === 1)),
      options: tag === 'select' ? Array.from(el.options).filter((o) => !o.disabled && text(o.text)).slice(0, 15).map((o) => text(o.text)) : null,
      hint,
      css,
      landmark,
    });
  }
  return out;
}
"""

_VISIBLE_CHALLENGES_JS = (
    "frames => frames.filter(f => { const r = f.getBoundingClientRect();"
    # hCaptcha parks a hidden challenge frame far above any page with a form: nobody has been challenged until it is shown
    " return r.width > 30 && r.height > 30 && r.bottom + scrollY > 0 && r.right + scrollX > 0"
    " && f.checkVisibility({ opacityProperty: true, visibilityProperty: true }); }).length"
)


def _lit(value: str) -> str:
    """A Python string literal for value (JSON strings are valid Python literals)."""
    return json.dumps(value)


def _by_role(role: str, name: str | None = None) -> str:
    return f"get_by_role({_lit(role)}, name={_lit(name)}, exact=True)" if name else f"get_by_role({_lit(role)})"


def observe(page: Page, is_blocked: Callable[[str], bool] = lambda url: False) -> Observation:
    """
    The page's interactive elements, each with a replayable locator: get_by_role(role, name=…, exact=True) inside its
    page region (main content, header, footer or a named navigation) when unique there, else on the page, otherwise
    a CSS fallback. Links to blocked pages are left out. Scoping keeps a replayed step on the same element when other parts of the page change.
    """
    raw = page.evaluate(_OBSERVE_JS)
    elements: list[PageElement] = []
    for r in raw:
        css, landmark, hint = r.pop("css"), r.pop("landmark"), r.pop("hint")
        if r["href"] and is_blocked(r["href"]):
            continue
        locator = f"page.locator({_lit(css)})"
        if r["name"]:
            role, name = r["role"], r["name"]
            scope = None
            if landmark:
                scope = (
                    page.get_by_role(landmark["role"], name=landmark["name"], exact=True)
                    if landmark.get("name")
                    else page.get_by_role(landmark["role"])
                )
            if scope is not None and scope.count() == 1 and scope.get_by_role(role, name=name, exact=True).count() == 1:
                locator = f"page.{_by_role(landmark['role'], landmark.get('name'))}.{_by_role(role, name)}"
            elif page.get_by_role(role, name=name, exact=True).count() == 1:
                locator = f"page.{_by_role(role, name)}"
        elements.append(PageElement.model_validate({**r, "name": r["name"] or hint, "locator": locator}))

    body_text = page.evaluate("() => document.body ? document.body.innerText : ''")
    # Only a *visible* challenge counts: many storefronts load CAPTCHA scripts on every page without showing one.
    challenges = page.locator('iframe[src*="captcha" i], iframe[src*="challenges.cloudflare.com"]').evaluate_all(_VISIBLE_CHALLENGES_JS)
    blocked = challenges > 0 or bool(CAPTCHA_TEXT.search(body_text))
    return Observation(
        url=page.url,
        title=page.title(),
        status="blocked-captcha" if blocked else "ok",
        elements=elements,
        text=re.sub(r"\s+", " ", body_text)[:1500],
    )


def _element(obs: Observation, ref: int) -> PageElement | None:
    return next((e for e in obs.elements if e.ref == ref), None)


def code_for(action: Action, obs: Observation) -> str:
    """The Playwright (Python) statement that replays an action, for evidence and generated tests."""
    match action:
        case Click(ref=ref):
            el = _element(obs, ref)
            return f"{el.locator}.{'dblclick' if action.double else 'click'}()" if el else f"# click on unknown element {ref}"
        case Fill(ref=ref, value=value):
            el = _element(obs, ref)
            if el and el.role == "combobox":
                return f"{el.locator}.select_option(label={_lit(value)})"
            return f"{el.locator}.fill({_lit(value)})" if el else f"# fill on unknown element {ref}"
        case Goto(path=path):
            return f"page.goto({_lit(path)})"
        case Back():
            return "page.go_back()"
        case Done(reason=reason):
            return f"# done: {reason.replace(chr(10), ' ')}"
    raise ValueError(f"unknown action {action!r}")


def execute(page: Page, action: Action, obs: Observation, index: int, base_url: str | None = None) -> Step:
    """Carries out an action. A goto path is on the target's site (base_url), even if a link has led somewhere else."""
    url_before = page.url
    step = Step(index=index, action=action, code=code_for(action, obs), url_before=url_before, url_after=url_before)
    try:
        match action:
            case Click(ref=ref) | Fill(ref=ref):
                el = _element(obs, ref)
                if not el:
                    raise ValueError(f"No element with ref {ref} on the page")
                target = page.locator(f'[data-xt-ref="{ref}"]')
                if isinstance(action, Click):
                    (target.dblclick if action.double else target.click)(timeout=ACTION_TIMEOUT)
                elif el.role == "combobox":
                    target.select_option(label=action.value, timeout=ACTION_TIMEOUT)
                else:
                    target.fill(action.value, timeout=ACTION_TIMEOUT)
            case Goto(path=path):
                if not path.startswith("/") or path.startswith("//"):
                    raise ValueError(f'goto only accepts same-site paths, got "{path}"')
                page.goto(urljoin(base_url or page.url, path), timeout=LOAD_TIMEOUT)
            case Back():
                page.go_back(timeout=LOAD_TIMEOUT)
            case Done():
                pass
        try:
            page.wait_for_load_state("load", timeout=LOAD_TIMEOUT)
        except PlaywrightError:
            pass
    except (PlaywrightError, ValueError) as err:
        step.ok = False
        step.error = str(err).split("\n")[0]
    step.url_after = page.url
    return step


class RequestTracker:
    """
    Waits for the answers to the requests a page's scripts send. A page that is already loaded counts as loaded while a
    form is being sent in the background, so without this a result could be read before it is shown.
    """

    MOST = 5.0
    """Seconds to wait at most: a page may keep a request open on purpose."""

    def __init__(self, page: Page, is_allowed: Callable[[str], bool]) -> None:
        self.page, self.is_allowed = page, is_allowed
        self.open: set[Request] = set()
        page.on("request", self._sent)
        page.on("requestfinished", self.open.discard)
        page.on("requestfailed", self.open.discard)
        page.on("framenavigated", self._navigated)

    def _sent(self, req: Request) -> None:
        if req.resource_type in ("xhr", "fetch") and self.is_allowed(req.url):
            self.open.add(req)

    def _navigated(self, frame: Frame) -> None:
        if frame.parent_frame is None:
            self.open.difference_update([r for r in self.open if r.frame == frame])  # in place: the handlers hold this set

    def wait(self) -> None:
        """Returns once nothing is open, and the page has had a moment to show the last answer."""
        deadline = time.monotonic() + self.MOST
        try:
            self.page.wait_for_timeout(50)
            while self.open and time.monotonic() < deadline:
                while self.open and time.monotonic() < deadline:
                    self.page.wait_for_timeout(25)
                self.page.wait_for_timeout(75)
        except PlaywrightError:
            pass


def host_checker(allowed_hosts: list[str]) -> Callable[[str], bool]:
    allowed = {h.lower() for h in allowed_hosts}

    def is_allowed(url: str) -> bool:
        try:
            return (urlsplit(url).hostname or "").lower() in allowed
        except ValueError:
            return False

    return is_allowed


def path_blocker(blocked_paths: list[str]) -> Callable[[str], bool]:
    """Whether a URL is one of the pages a profile rules out, or below one."""
    ruled_out = [p.rstrip("/").lower() for p in blocked_paths]

    def is_blocked(url: str) -> bool:
        path = unquote(urlsplit(url).path).split(";")[0].lower()  # ";jsessionid=…" is not part of the page
        path = re.sub(r"/+", "/", path)
        return any(path == p or path.startswith(p + "/") for p in ruled_out)

    return is_blocked


def install_host_guard(
    context: BrowserContext, is_allowed: Callable[[str], bool], blocked: list[str], is_blocked: Callable[[str], bool] = lambda url: False
) -> None:
    """
    Safety net: pages the profile rules out are never requested, and the browser may load assets from anywhere (CDNs), but may only navigate to or send data to
    (non-GET) allowed hosts. Blocked requests are recorded.
    """

    def handle(route: Route) -> None:
        req = route.request
        url = req.url
        if is_allowed(url) and is_blocked(url):
            blocked.append(f"{req.method} {url}")
            route.abort("blockedbyclient")
        elif url.startswith(("data:", "blob:")) or is_allowed(url):
            route.continue_()
        elif req.is_navigation_request() or req.method != "GET":
            blocked.append(f"{req.method} {url}")
            route.abort("blockedbyclient")
        else:
            route.continue_()

    context.route("**/*", handle)


class AuthError(Exception):
    pass


def signed_out(page: Page, profile: Profile) -> bool:
    """Whether a site the agent signs in to is asking for a password again."""
    return isinstance(profile.auth, FormLoginAuth) and page.locator(profile.auth.password_field).count() > 0


def sign_in(context: BrowserContext, profile: Profile, env: Mapping[str, str]) -> None:
    """
    Signs in with a separate browser context and hands its cookies to this one. The context being recorded never sees
    the password, so it cannot end up in the trace or the network log.
    """
    if profile.auth.type == "none":
        return
    assert context.browser is not None
    private = context.browser.new_context()
    try:
        install_host_guard(private, host_checker(profile.allowed_hosts), [], path_blocker(profile.blocked_paths))
        authenticate(private.new_page(), profile, env)
        context.add_cookies(private.cookies())  # type: ignore[arg-type]
    finally:
        private.close()


def authenticate(page: Page, profile: Profile, env: Mapping[str, str]) -> None:
    """Signs in, or gets past a storefront password page. Credentials are read from the environment, never from config."""
    auth = profile.auth
    if isinstance(auth, FormLoginAuth):
        if missing := profile.missing_secrets(env):
            raise AuthError(f"Set {' and '.join(missing)} to sign in to {profile.name}")
        page.goto(urljoin(profile.base_url, auth.path))
        page.locator(auth.username_field).first.fill(env[auth.username_env])
        page.locator(auth.password_field).first.fill(env[auth.password_env])
        try:
            with page.expect_navigation(timeout=LOAD_TIMEOUT):
                page.locator(auth.password_field).first.press("Enter")
        except PlaywrightError:
            pass  # no navigation: the check below decides
        page.wait_for_load_state("load")
        if signed_out(page, profile):
            raise AuthError(f"The username and password were not accepted for {profile.name}: the account may no longer exist")
        return
    if not isinstance(auth, StorefrontPasswordAuth):
        return
    password = env.get(auth.password_env)
    if not password:
        raise AuthError(f"Set {auth.password_env} to the storefront password for {profile.name}")
    page.goto(urljoin(profile.base_url, auth.path))
    field = page.locator('input[type="password"]').first
    if field.count() == 0:
        return  # store is not password protected right now
    field.fill(password)
    try:
        with page.expect_navigation(timeout=LOAD_TIMEOUT):
            field.press("Enter")
    except PlaywrightError:
        pass  # no navigation: the check below decides
    page.wait_for_load_state("load")
    if urlsplit(page.url).path.startswith(auth.path) and page.locator('input[type="password"]').count() > 0:
        raise AuthError(f"Storefront password was not accepted for {profile.name}")
