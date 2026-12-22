import pytest

from exploratest.models import Detection, fingerprint, fingerprint_of, normalize_path
from exploratest.oracles import ORACLE_IDS, cart_invariants, create_oracles, rule_of


def test_fingerprints_are_stable_and_match_the_original_version() -> None:
    # the same bug has the same fingerprint as in the TypeScript version, so history and tests carry over
    assert fingerprint("broken-links", "404", "http://127.0.0.1:4400/shipping") == "fp-b69492be"
    assert fingerprint("broken-links", "404", "http://127.0.0.1:9999/shipping") == "fp-b69492be"  # host and port do not matter
    d = Detection(oracle="http-5xx", rule="POST 500", severity="sev-high", title="t", detail="d", url="http://x/cart/update")
    assert fingerprint_of(d) == "fp-6d537183"


def test_paths_are_normalised_so_ids_and_numbers_dedupe() -> None:
    assert normalize_path("http://x/products/12?ref=3") == "/products/:n"
    assert normalize_path("http://x/orders/0f8fad5b-d9cb-469f-a165-70867728950e") == "/orders/:id"


def test_rule_keys_ignore_quoted_values_and_numbers() -> None:
    assert (
        rule_of("TypeError: Cannot read properties of undefined (reading 'render')")
        == 'TypeError: Cannot read properties of undefined (reading "")'
    )
    assert rule_of("Error 42 at line 7\nstack") == "Error n at line n"


def cart(items: list[int], subtotal: int, total: int, discount: int = 0) -> dict:
    return {
        "item_count": len(items),
        "items": [{"final_line_price": p} for p in items],
        "items_subtotal_price": subtotal,
        "total_price": total,
        "cart_level_discount_applications": [{"total_allocated_amount": discount}] if discount else [],
    }


def test_cart_invariants() -> None:
    assert cart_invariants(cart([2000, 1200], 3200, 2200, 1000)) == []
    assert [r for r, _ in cart_invariants(cart([], 0, -1000, 1000))] == ["total-not-negative", "empty-cart-total-zero"]
    assert [r for r, _ in cart_invariants(cart([2000], 1999, 1999))] == ["subtotal-equals-lines"]
    assert [r for r, _ in cart_invariants(cart([2000], 2000, 1500))] == ["total-equals-subtotal-minus-discounts"]


def test_creates_known_oracles_only() -> None:
    assert [o.id for o in create_oracles(ORACLE_IDS)] == ORACLE_IDS
    with pytest.raises(ValueError, match="Unknown oracle"):
        create_oracles(["telepathy"])
