import re
from typing import Dict, List, Optional, Tuple


BLOCKED_WORDS = ("DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "<SCRIPT")


def validate_payment_input(
    card_last4: str,
    merchant: str,
    amount_usd: float,
) -> Tuple[bool, Optional[str]]:
    """Validate payment fields and reject unsafe input characters."""
    if not re.fullmatch(r"\d{4}", card_last4.strip()):
        return False, "Card last 4 digits must be exactly 4 numbers."

    cleaned_merchant = merchant.strip()
    if not cleaned_merchant or len(cleaned_merchant) > 60:
        return False, "Merchant name must be 1 to 60 characters."

    upper_merchant = cleaned_merchant.upper()
    if ";" in cleaned_merchant or "--" in cleaned_merchant:
        return False, "Unsafe characters detected in merchant name."
    if any(word in upper_merchant for word in BLOCKED_WORDS):
        return False, "Blocked keyword detected in input."

    if amount_usd <= 0 or amount_usd > 50000:
        return False, "Amount must be between $0.01 and $50,000."

    return True, None


def evaluate_transaction(
    card_last4: str,
    merchant: str,
    amount_usd: float,
    recent_history: List[Dict],
    high_risk_merchants: Optional[List[str]] = None,
) -> Dict:
    """
    Evaluate a payment using 3 clear rules:
    1. Blocked/high-risk merchant check
    2. High-amount check (> $1,000)
    3. Duplicate retry check (same card + merchant + amount in recent list)
    """
    high_risk = {m.lower() for m in (high_risk_merchants or ["CryptoX Exchange"])}
    reasons: List[str] = []

    if merchant.strip().lower() in high_risk:
        reasons.append("High-risk merchant flagged for review")

    if amount_usd > 1000.0:
        reasons.append("Amount exceeds $1,000 single-transaction limit")

    # Check for duplicate retry using exact (card, merchant, amount) match
    for txn in recent_history:
        if (
            txn.get("card_last4") == card_last4
            and txn.get("merchant", "").lower() == merchant.strip().lower()
            and abs(float(txn.get("amount_usd", 0)) - amount_usd) < 0.01
        ):
            reasons.append("Duplicate payment retry detected")
            break

    status = "flagged" if reasons else "approved"
    return {
        "card_last4": card_last4,
        "merchant": merchant.strip(),
        "amount_usd": round(amount_usd, 2),
        "status": status,
        "reasons": reasons if reasons else ["Passed all payment checks"],
    }


def sanitize_search_filter(query: str) -> Tuple[bool, str]:
    """Allow only simple alphanumeric/space search terms for table filtering."""
    q = query.strip()
    if not q:
        return True, ""
    if ";" in q or "--" in q or any(w in q.upper() for w in BLOCKED_WORDS):
        return False, "Unsafe filter input blocked."
    if not re.fullmatch(r"[a-zA-Z0-9\s._-]+", q):
        return False, "Only letters, numbers, and spaces are allowed."
    return True, q.lower()
