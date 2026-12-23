from pathlib import Path

import pytest

from exploratest.browser_agent import path_blocker
from exploratest.config import CATEGORIES, ConfigError, interpolate_env, load_catalog, load_profile, plan_charters, resolve_inputs
from exploratest.oracles import bank_invariants, money

ROOT = Path(__file__).resolve().parents[2]


def test_interpolates_environment_variables_with_defaults() -> None:
    assert interpolate_env("${A}-${B:-two}", {"A": "one"}) == "one-two"
    assert interpolate_env("${B:-two}", {"B": ""}) == "two"
    with pytest.raises(ConfigError, match="MISSING is not set"):
        interpolate_env("${MISSING}", {})


def test_loads_the_demo_shop_profile_with_a_base_url_override() -> None:
    p = load_profile("demo-shop", ROOT, {"EXPLORATEST_BASE_URL": "http://localhost:9999"})
    assert p.base_url == "http://localhost:9999"
    assert p.auth.type == "none"
    assert "cart-math" in p.oracles


def test_shopify_profile_reads_the_password_variable_name_never_a_password() -> None:
    p = load_profile("shopify-store", ROOT, {})
    assert p.auth.type == "storefront_password"
    assert p.auth.password_env == "SHOPIFY_STOREFRONT_PASSWORD"
    assert p.security_tests == "passive_only" and p.load_tests is False and p.payments == "test_mode_only"


def test_rejects_bad_target_names_and_hosts_outside_the_allowlist(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="Invalid target name"):
        load_profile("../etc", ROOT, {})
    with pytest.raises(ConfigError, match="not found"):
        load_profile("nope", ROOT, {})
    (tmp_path / "targets" / "evil").mkdir(parents=True)
    text = (
        (ROOT / "targets" / "demo-shop" / "profile.yaml")
        .read_text(encoding="utf-8")
        .replace("${EXPLORATEST_BASE_URL:-http://127.0.0.1:4400}", "https://evil.test")
    )
    (tmp_path / "targets" / "evil" / "profile.yaml").write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match="must be listed in allowed_hosts"):
        load_profile("evil", tmp_path, {})


def test_catalogue_loads_whole_missions() -> None:
    charters, inputs = load_catalog(ROOT)
    assert len(charters) == 34
    assert len({c.id for c in charters}) == 34, "charter ids are unique"
    assert inputs["search_queries"], "search resilience has its own queries"
    assert {c.category for c in charters} == set(CATEGORIES), "every category has at least one approach"
    # approaches 1-20 in the README's order: an approach's number is its place in the catalogue
    ids = [c.id for c in charters]
    assert ids[:6] == [
        "cart-quantity-boundaries",
        "discount-lifecycle",
        "checkout-form-inputs",
        "landmark-navigation",
        "accessibility-sweep",
        "newsletter-signup",
    ]
    assert (ids[6], ids[11], ids[19]) == ("basket-persistence", "price-calculation-integrity", "duplicate-order-prevention")
    checkout = next(c for c in charters if c.id == "checkout-form-inputs")
    # commas inside a mission must not cut it short (they did before the values were quoted)
    assert checkout.mission.discover == "crashes, injection or unclear errors"
    assert "boundary_numbers" in inputs


def test_planner_respects_budget_priority_and_choice() -> None:
    charters, inputs = load_catalog(ROOT)
    profile = load_profile("demo-shop", ROOT, {})
    short = plan_charters(charters, profile, "short")
    assert [c.id for c in short] == ["cart-quantity-boundaries", "discount-lifecycle"]
    assert all(c.max_steps == 20 for c in short)
    chosen = plan_charters(charters, profile, "short", ["newsletter-signup", "accessibility-sweep", "landmark-navigation"])
    assert len(chosen) == 3  # charters picked by name all run
    discount = next(c for c in plan_charters(charters, profile, "full") if c.id == "discount-lifecycle")
    assert [g.set for g in resolve_inputs(discount, inputs, profile)] == [
        "test_data.discount_codes",
        "discount_codes_generic",
        "boundary_numbers",
    ]


def test_the_bank_profile_signs_in_from_the_environment_and_rules_out_shared_pages() -> None:
    p = load_profile("parabank", ROOT, {})
    assert p.missing_secrets({}) == ["PARABANK_USERNAME", "PARABANK_PASSWORD"]
    assert p.missing_secrets({"PARABANK_USERNAME": "u", "PARABANK_PASSWORD": "p"}) == []
    assert load_profile("demo-shop", ROOT, {}).missing_secrets({}) == []
    charters, _ = load_catalog(ROOT)
    assert len(plan_charters(charters, p, "full")) == 14
    assert not any(
        c.id.startswith("bank-") for t in ("demo-shop", "shopify-store") for c in plan_charters(charters, load_profile(t, ROOT, {}), "full")
    )
    is_blocked = path_blocker(p.blocked_paths)
    site = "https://parabank.parasoft.com/parabank"
    assert all(
        is_blocked(site + u)
        for u in ["/admin.htm", "/admin.htm;jsessionid=A1", "//ADMIN.htm?x=1", "/%61dmin.htm", "/services/bank/cleanDB"]
    )
    assert not any(is_blocked(site + u) for u in ["/services.htm", "/services_proxy/bank/accounts", "/transfer.htm", "/index.htm"])


@pytest.mark.parametrize(
    ("text", "cents"), [("$1,250.50", 125050), ("-$20.00", -2000), ("$-20", -2000), ("0.5", 50), ("NaN", None), ("", None), ("--5", None)]
)
def test_reads_amounts_of_money(text: str, cents: int | None) -> None:
    assert money(text) == cents


def test_bank_money_rules() -> None:
    assert bank_invariants([["1", "$5.00"], ["2", "-$2.00"], ["Total", "$3.00"]], "$10.00 has been transferred from account #1") == []
    assert [r for r, _ in bank_invariants([["1", "$5.00"], ["Total", "$6.00"]], "")] == ["total-equals-accounts"]
    assert [r for r, _ in bank_invariants([["1", "$NaN"], ["Total", "$6.00"]], "")] == ["balance-is-an-amount"]
    paid = "Bill Payment to A in the amount of $-5.00 from account 1 was successful."
    assert bank_invariants([], paid) == [("only-positive-amounts-move", "Bill payment of $-5.00 was accepted")]
