"""The financial invariants, from the bank's books before and after a step."""

from __future__ import annotations

import pytest

from exploratest.ledger import INVARIANTS, Books, Entry, Movement, broken_invariants, cents, shown_differently

A, B = "101", "102"


def books(a: int, b: int, lines_a: list[Entry] | None = None, lines_b: list[Entry] | None = None) -> Books:
    return Books({A: a, B: b}, {A: lines_a or [], B: lines_b or []})


def debit(n: int, amount: int) -> Entry:
    return Entry(f"d{n}", "Debit", amount)


def credit(n: int, amount: int) -> Entry:
    return Entry(f"c{n}", "Credit", amount)


def transfer(typed: str = "10", ok: bool | None = True, at: float = 0.0, target: str = B) -> Movement:
    return Movement("transfer", A, target, typed, ok, at)


START = books(10000, 5000)


def rules(after: Books, *moves: Movement, before: Books = START, opening: Books = START) -> list[str]:
    return [rule for rule, _ in broken_invariants(opening, before, after, list(moves))]


def test_a_correct_transfer_payment_and_refusal_break_nothing() -> None:
    assert rules(books(9000, 6000, [debit(1, 1000)], [credit(1, 1000)]), transfer()) == []
    assert rules(books(8000, 5000, [debit(1, 2000)]), Movement("billpay", A, None, "20.00", True)) == []
    assert rules(START, transfer(ok=False)) == []
    assert rules(books(10000, 5000, [debit(1, 1000), credit(1, 1000)]), transfer(target=A)) == []  # to the same account
    assert rules(START) == []


@pytest.mark.parametrize(
    ("after", "moves", "rule", "says"),
    [
        (books(9000, 5900, [debit(1, 1000)], [credit(1, 900)]), [transfer()], "debits-equal-credits", "account 102 rose by $9.00 instead of $10.00"),
        (books(9000, 5000, [debit(1, 1000)], [credit(1, 1000)]), [transfer()], "debits-equal-credits", "account 102 did not change"),
        (books(9000, 5000), [transfer(ok=False)], "failed-moves-nothing", "Transfer of $10.00 failed, but account 101 fell by $10.00"),
        (books(10000, 5000, [debit(1, 1000)]), [transfer(ok=False)], "failed-moves-nothing", "1 new history line"),
        (books(9000, 6000, [debit(1, 1000)]), [transfer()], "completed-in-history", "missing a credit of $10.00 in account 102"),
        (books(8000, 7000, [debit(1, 1000)], [credit(1, 1000)]), [transfer()], "no-duplicates", "moved the money 2 times"),
        (books(9500, 5000), [], "balances-reconcile", "Account 101 shows $95.00"),
    ],
)  # fmt: skip
def test_each_broken_invariant_is_named_with_the_facts(after: Books, moves: list[Movement], rule: str, says: str) -> None:
    broken = broken_invariants(START, START, after, moves)
    assert rule in [r for r, _ in broken]
    assert says in next(message for r, message in broken if r == rule)


def test_a_double_click_that_pays_twice_is_a_duplicate_but_two_payments_on_purpose_are_not() -> None:
    twice = books(8000, 7000, [debit(1, 1000), debit(2, 1000)], [credit(1, 1000), credit(2, 1000)])
    assert rules(twice, transfer(at=1.0), transfer(at=1.05)) == ["no-duplicates"]
    assert rules(twice, transfer(at=1.0), transfer(at=9.0)) == []
    again = Movement("transfer", A, B, "10", True, 1.05, page=1)  # the form was opened again in between
    assert rules(twice, transfer(at=1.0), again) == []
    # the bank refused the second click, as it should
    once = books(9000, 6000, [debit(1, 1000)], [credit(1, 1000)])
    assert rules(once, transfer(at=1.0), transfer(at=1.05, ok=False)) == []


def test_balances_reconcile_over_many_transactions_not_only_the_last() -> None:
    before = books(9000, 6000, [debit(1, 1000)], [credit(1, 1000)])
    after = books(7000, 8000, [debit(1, 1000), debit(2, 2000)], [credit(1, 1000), credit(2, 2000)])
    assert rules(after, transfer("20"), before=before) == []
    # a line that disappears from the history later on is noticed, though no money moved in this step
    lost = books(7000, 8000, [debit(2, 2000)], [credit(1, 1000), credit(2, 2000)])
    assert rules(lost, before=after) == ["balances-reconcile"]


def test_what_cannot_be_known_is_not_judged() -> None:
    # no answer was seen: it may have happened, but not half of it
    assert rules(books(9000, 6000, [debit(1, 1000)], [credit(1, 1000)]), transfer(ok=None)) == []
    assert rules(START, transfer(ok=None)) == []
    assert rules(books(9000, 5000, [debit(1, 1000)]), transfer(ok=None)) == ["debits-equal-credits"]
    # an amount written another way: only the customer's total is certain
    assert rules(books(0, 15000, [debit(1, 10000)], [credit(1, 10000)]), transfer("1e2")) == []
    # accounts that disappear, such as when the site is reset, are not a finding
    assert rules(Books({}, {}), transfer()) == []


def test_amounts_are_read_exactly() -> None:
    assert [cents(v) for v in (100.1, "25", -0.01, 515.5, 1e3)] == [10010, 2500, -1, 51550, 100000]
    assert [cents(v) for v in ("10.999", "ten", None, "")] == [None] * 4


def test_the_ten_invariants_are_numbered_in_order() -> None:
    assert [i.id for i in INVARIANTS.values()] == [f"FI{n:02}" for n in range(1, 11)]


def test_zero_and_negative_amounts() -> None:
    assert rules(START, transfer("0")) == []  # accepted, but nothing happened
    assert rules(books(10000, 5000, [debit(1, 0)], [credit(1, 0)]), transfer("0")) == ["zero-moves-nothing"]
    assert rules(books(10100, 4900, [debit(1, -100)], [credit(1, -100)]), transfer("-1")) == ["negative-is-rejected"]
    assert rules(START, transfer("-1", ok=False)) == []


def test_money_that_reaches_an_account_the_transaction_did_not_name() -> None:
    before = Books({A: 10000, B: 5000, "103": 0}, {A: [], B: [], "103": []})
    after = Books({A: 9000, B: 5000, "103": 1000}, {A: [debit(1, 1000)], B: [], "103": [credit(1, 1000)]})
    broken = broken_invariants(before, before, after, [transfer()])
    assert [r for r, _ in broken] == ["right-accounts"] and "account 103 rose by $10.00" in broken[0][1]


def test_fractions_of_a_cent_are_rounded_the_same_way_on_both_sides() -> None:
    even = books(9000, 6000, [debit(1, 1000)], [credit(1, 1000)])
    assert rules(even, transfer("10.004")) == []
    uneven = books(9000, 6001, [debit(1, 1000)], [credit(1, 1001)])
    assert rules(uneven, transfer("10.005")) == ["precision-kept"]
    kept = books(9000, 6000, [debit(1, 1000)], [credit(1, 1000)])
    kept.fractions.add("The balance of account 101 is 89.995, which is not a whole number of cents")
    assert rules(kept, transfer("10.005")) == ["precision-kept"]


def test_a_transaction_needs_the_money_to_be_there() -> None:
    after = books(-1000, 16000, [debit(1, 11000)], [credit(1, 11000)])
    assert rules(after, transfer("110")) == ["within-balance"]
    assert rules(books(0, 15000, [debit(1, 10000)], [credit(1, 10000)]), transfer("100")) == []  # the whole balance


def test_a_page_that_shows_another_balance() -> None:
    assert shown_differently([[A, "$100.00"], [B, "$50.00"], ["Total", "$150.00"]], START) is None
    assert "shows $90.00 for account 101" in (shown_differently([[A, "$90.00"]], START) or "")
