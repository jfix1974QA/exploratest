"""Target profiles (targets/<name>/profile.yaml) and the charter catalogue (catalog/*.yaml)."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlsplit

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

Mode = Literal["short", "medium", "full"]
MODES: tuple[Mode, ...] = ("short", "medium", "full")
Env = Mapping[str, str]


class ConfigError(Exception):
    """A problem the user can fix in their configuration or environment."""


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Budget(_Model):
    charters: int = Field(gt=0)
    steps_per_charter: int = Field(gt=0)
    minutes_per_charter: float = Field(default=10, gt=0)
    """Time budget: a session stops when it has run this long, even with steps left."""


class Budgets(_Model):
    short: Budget
    medium: Budget
    full: Budget

    def for_mode(self, mode: Mode) -> Budget:
        return getattr(self, mode)


class NoAuth(_Model):
    type: Literal["none"]


class StorefrontPasswordAuth(_Model):
    type: Literal["storefront_password"]
    password_env: str = Field(min_length=1)
    path: str = "/password"

    @field_validator("path")
    @classmethod
    def _path(cls, v: str) -> str:
        if not v.startswith("/"):
            raise ValueError("path must start with /")
        return v


class FormLoginAuth(_Model):
    """A sign-in form with a username and a password, both read from the environment."""

    type: Literal["form_login"]
    username_env: str = Field(min_length=1)
    password_env: str = Field(min_length=1)
    path: str = Field(pattern=r"^/([^/]|$)")
    username_field: str = 'input[name="username"]'
    password_field: str = 'input[type="password"]'  # noqa: S105 - a selector


class BusinessRule(_Model):
    """A rule the application must keep, in plain words, and the checks (oracle or oracle:rule) that verify it."""

    id: str = Field(pattern=r"^[a-z0-9-]+$")
    rule: str = Field(min_length=3)
    checked_by: list[str] = []
    """Deterministic checks for this rule; empty means only the AI evaluator judges it."""

    def covers(self, oracle: str, rule: str) -> bool:
        return any(c == oracle or c == f"{oracle}:{rule}" for c in self.checked_by)


class AiSettings(_Model):
    """The AI that reasons for this target, when it is not the default (OpenAI, set in the environment)."""

    provider: Literal["claude"]
    model: str = Field(default="claude-opus-5-6", min_length=1)
    effort: Literal["low", "medium", "high", "xhigh", "max"] = "medium"


class Profile(_Model):
    name: str = Field(min_length=1)
    base_url: str
    allowed_hosts: list[Annotated[str, Field(min_length=1)]] = Field(min_length=1)
    start_path: str = "/"
    auth: Annotated[NoAuth | StorefrontPasswordAuth | FormLoginAuth, Field(discriminator="type")] = NoAuth(type="none")
    blocked_paths: list[Annotated[str, Field(pattern=r"^/([^/]|$)")]] = []
    """Pages the agent must never open, with everything below them: sign-out, administration, other customers' data."""
    local_reset: Annotated[str, Field(pattern=r"^/([^/]|$)")] | None = None
    """A path that puts the sample data back when it is sent a POST. Only used on a copy that runs on this computer."""
    areas: list[str] = Field(min_length=1)
    security_tests: Literal["none", "passive_only", "active"]
    load_tests: bool
    captcha_policy: Literal["stop_and_flag"]
    payments: Literal["none", "test_mode_only"]
    personas: list[str] = []
    oracles: list[str] = Field(min_length=1)
    test_data: dict[str, list[str]] = {}
    budgets: Budgets
    ai: AiSettings | None = None
    state: dict[str, str] = {}
    """Application state to observe after every step: a name and a same-site path that returns JSON (cart: /cart.js)."""
    business_rules: list[BusinessRule] = []
    """The business rules the agent judges behaviour against."""

    @field_validator("state")
    @classmethod
    def _state_paths(cls, v: dict[str, str]) -> dict[str, str]:
        if any(not p.startswith("/") or p.startswith("//") for p in v.values()):
            raise ValueError("state paths must start with a single /")
        return v

    def missing_secrets(self, env: Env) -> list[str]:
        """The environment variables the target's sign-in needs that are not set."""
        names = [getattr(self.auth, field, None) for field in ("username_env", "password_env")]
        return [n for n in names if n and not env.get(n)]

    def rule_for(self, oracle: str, rule: str) -> BusinessRule | None:
        """The business rule a deterministic check's finding breaks, if the profile names one."""
        return next((r for r in self.business_rules if r.covers(oracle, rule)), None)

    @field_validator("base_url")
    @classmethod
    def _url(cls, v: str) -> str:
        parts = urlsplit(v)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ValueError("base_url must be a valid http(s) URL")
        return v

    @field_validator("start_path")
    @classmethod
    def _start(cls, v: str) -> str:
        if not v.startswith("/"):
            raise ValueError("start_path must start with /")
        return v

    @model_validator(mode="after")
    def _host_allowed(self) -> Profile:
        host = urlsplit(self.base_url).hostname
        if host not in self.allowed_hosts:
            raise ValueError(f'base_url host "{host}" must be listed in allowed_hosts')
        return self


class Mission(_Model):
    explore: str
    with_: str = Field(alias="with")
    discover: str

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


CATEGORIES = {
    "functional": "Functional exploration",
    "boundary": "Boundary and negative testing",
    "navigation": "Navigation and usability",
    "resilience": "Resilience and integration",
    "security": "Security and data integrity",
}
"""The five groups of exploratory testing approaches, in the order they are shown."""
Category = Literal["functional", "boundary", "navigation", "resilience", "security"]


class Charter(_Model):
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    title: str = Field(min_length=1)
    area: str = Field(min_length=1)
    category: Category
    technique: str = Field(min_length=1)
    mission: Mission
    start_paths: list[str] = ["/"]
    inputs: list[str] = []
    oracles: list[str] = Field(min_length=1)
    priority: int = Field(ge=1, le=5)

    @field_validator("start_paths")
    @classmethod
    def _paths(cls, v: list[str]) -> list[str]:
        if not v or any(not p.startswith("/") for p in v):
            raise ValueError("start_paths must be paths starting with /")
        return v


class Catalog(_Model):
    charters: list[Charter] = Field(min_length=1)


InputSets = dict[str, list[str]]

_ENV_REF = re.compile(r"\$\{([A-Z0-9_]+)(?::-([^}]*))?\}")
_TARGET = re.compile(r"^[a-z0-9-]+$")


def interpolate_env(text: str, env: Env | None = None) -> str:
    """Replaces ${VAR} and ${VAR:-default} with environment values. Unset without a default is an error."""
    env = os.environ if env is None else env

    def sub(m: re.Match[str]) -> str:
        value = env.get(m.group(1))
        if value:
            return value
        if m.group(2) is not None:
            return m.group(2)
        raise ConfigError(f"Environment variable {m.group(1)} is not set")

    return _ENV_REF.sub(sub, text)


def _issues(err: ValidationError) -> str:
    return "\n".join(f"  - {'.'.join(str(p) for p in e['loc']) or '(root)'}: {e['msg']}" for e in err.errors())


def load_profile(target: str, root: Path | str = ".", env: Env | None = None) -> Profile:
    if not _TARGET.match(target):
        raise ConfigError(f'Invalid target name "{target}"')
    file = Path(root) / "targets" / target / "profile.yaml"
    try:
        text = file.read_text(encoding="utf-8")
    except OSError:
        raise ConfigError(f"Target profile not found: {file}") from None
    try:
        return Profile.model_validate(yaml.safe_load(interpolate_env(text, env)))
    except ValidationError as err:
        raise ConfigError(f"Invalid {file}:\n{_issues(err)}") from None


def list_targets(root: Path | str = ".") -> list[str]:
    base = Path(root) / "targets"
    return sorted(p.name for p in base.iterdir() if (p / "profile.yaml").is_file() and _TARGET.match(p.name))


def target_names(root: Path | str = ".") -> dict[str, str]:
    """Each target's display name from its profile, such as "Demo Shop (local)", the bank first (no secrets are read)."""
    names: dict[str, str] = {}
    found = list_targets(root) if (Path(root) / "targets").is_dir() else []
    for target in sorted(found, key=lambda t: t != "parabank"):
        try:
            data = yaml.safe_load((Path(root) / "targets" / target / "profile.yaml").read_text(encoding="utf-8")) or {}
            names[target] = str(data.get("name") or target)
        except (OSError, yaml.YAMLError):
            names[target] = target
    return names


def target_label(target: str | None, names: Mapping[str, str]) -> str:
    """How a run's target is shown everywhere: its name and id, such as "Shopify QA store · shopify-store"."""
    if not target:
        return "Unknown target"
    name = names.get(target)
    return f"{name} · {target}" if name and name != target else target


def target_of_test(test_id: str) -> str | None:
    """The target a regression test belongs to, from its path: found/<target>/test_x.py::test_x."""
    parts = test_id.split("::")[0].split("/")
    return parts[1] if len(parts) >= 3 and parts[0] == "found" else None


def load_catalog(root: Path | str = ".") -> tuple[list[Charter], InputSets]:
    charters_file = Path(root) / "catalog" / "charters.yaml"
    inputs_file = Path(root) / "catalog" / "inputs.yaml"
    try:
        catalog = Catalog.model_validate(yaml.safe_load(charters_file.read_text(encoding="utf-8")))
    except ValidationError as err:
        raise ConfigError(f"Invalid {charters_file}:\n{_issues(err)}") from None
    raw_inputs = yaml.safe_load(inputs_file.read_text(encoding="utf-8"))
    if not isinstance(raw_inputs, dict) or not all(
        isinstance(k, str) and isinstance(v, list) and v and all(isinstance(x, str) for x in v) for k, v in raw_inputs.items()
    ):
        raise ConfigError(f"Invalid {inputs_file}: each input set must be a non-empty list of strings")
    inputs: InputSets = raw_inputs

    seen: set[str] = set()
    for c in catalog.charters:
        if c.id in seen:
            raise ConfigError(f'Duplicate charter id "{c.id}" in {charters_file}')
        seen.add(c.id)
        for name in c.inputs:
            if not name.startswith("test_data.") and name not in inputs:
                raise ConfigError(f'Charter "{c.id}" uses unknown input set "{name}"')
    return catalog.charters, inputs


class InputGroup(BaseModel):
    set: str
    values: list[str]


def resolve_inputs(charter: Charter, inputs: InputSets, profile: Profile) -> list[InputGroup]:
    """A charter's input sets with their names, including profile test data referenced as "test_data.<key>"."""
    groups = []
    for name in charter.inputs:
        values = profile.test_data.get(name.removeprefix("test_data."), []) if name.startswith("test_data.") else inputs.get(name, [])
        if values:
            groups.append(InputGroup(set=name, values=values))
    return groups


class PlannedCharter(Charter):
    max_steps: int
    max_minutes: float = 10


def plan_charters(
    charters: list[Charter], profile: Profile, mode: Mode, only: list[str] | None = None, every: bool = False
) -> list[PlannedCharter]:
    """
    The charters that apply: those whose area the target supports and whose oracles it enables, highest priority first,
    up to the mode's budget. Charters picked by name all run; the budget then limits only the steps per charter.
    every: leave out no charter for the budget, for the AI planner to choose from.
    """
    budget = profile.budgets.for_mode(mode)
    enabled = set(profile.oracles)
    picked = []
    for c in charters:
        if c.area not in profile.areas or (only and c.id not in only):
            continue
        oracles = [o for o in c.oracles if o in enabled]
        if oracles:
            picked.append(c.model_copy(update={"oracles": oracles}))
    picked.sort(key=lambda c: (-c.priority, c.id))
    if not only and not every:
        picked = picked[: budget.charters]
    return [
        PlannedCharter(**c.model_dump(by_alias=True), max_steps=budget.steps_per_charter, max_minutes=budget.minutes_per_charter)
        for c in picked
    ]
