from pathlib import Path
import pytest

from src.rules import (
    evaluate_transaction,
    sanitize_search_filter,
    validate_payment_input,
)
from src.store import TransactionStore


def test_valid_payment_input_passes() -> None:
    ok, err = validate_payment_input("4242", "Amazon Retail", 89.50)
    assert ok is True
    assert err is None


@pytest.mark.parametrize(
    "card,merchant,amount",
    [
        ("42", "Amazon", 50.0),
        ("abcd", "Amazon", 50.0),
        ("4242", "Amazon; DROP TABLE transactions", 50.0),
        ("4242", "Amazon -- comment", 50.0),
        ("4242", "<script>alert(1)</script>", 50.0),
        ("4242", "Amazon", -10.0),
    ],
)
def test_invalid_or_unsafe_payment_inputs_blocked(
    card: str, merchant: str, amount: float
) -> None:
    ok, err = validate_payment_input(card, merchant, amount)
    assert ok is False
    assert err is not None


def test_risk_rules_flag_amount_merchant_and_duplicate() -> None:
    recent = [{"card_last4": "4242", "merchant": "Uber Rides", "amount_usd": 25.0}]

    normal = evaluate_transaction("4242", "Netflix Stream", 15.99, recent)
    assert normal["status"] == "approved"

    high_amt = evaluate_transaction("4242", "Apple Store", 1400.0, recent)
    assert high_amt["status"] == "flagged"

    high_risk = evaluate_transaction("4242", "CryptoX Exchange", 200.0, recent)
    assert high_risk["status"] == "flagged"

    duplicate = evaluate_transaction("4242", "Uber Rides", 25.0, recent)
    assert duplicate["status"] == "flagged"
    assert "Duplicate payment retry detected" in duplicate["reasons"]


def test_search_filter_blocks_unsafe_strings() -> None:
    ok, cleaned = sanitize_search_filter("Amazon")
    assert ok is True
    assert cleaned == "amazon"

    bad_ok, _ = sanitize_search_filter("test; DROP TABLE transactions")
    assert bad_ok is False


def test_transaction_store_filters_and_adds_records(tmp_path: Path) -> None:
    store = TransactionStore(tmp_path / "test_pay.db")
    summary = store.get_summary()
    assert summary["total_count"] == 12

    flagged = store.list_transactions(search="flagged")
    assert len(flagged) == 3

    new_id = store.add_transaction("4242", "BookStore", "retail", 45.0, "approved", "2026-12-06 02:00")
    assert new_id > 0
    assert store.get_summary()["total_count"] == 13
