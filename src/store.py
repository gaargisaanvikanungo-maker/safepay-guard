from pathlib import Path
import sqlite3
from typing import Dict, List


SEED_TRANSACTIONS = [
    ("4242", "Amazon Retail", "ecommerce", 89.50, "approved", "2026-11-01 10:15"),
    ("4242", "Uber Rides", "transport", 18.25, "approved", "2026-11-01 14:20"),
    ("8811", "Swiggy Food", "dining", 12.40, "approved", "2026-11-02 19:05"),
    ("8811", "CryptoX Exchange", "crypto", 1450.00, "flagged", "2026-11-02 03:12"),
    ("1904", "Apple Store", "electronics", 1199.00, "flagged", "2026-11-03 16:40"),
    ("1904", "Delta Airlines", "travel", 640.00, "approved", "2026-11-03 17:02"),
    ("4242", "Netflix Stream", "subscription", 15.99, "approved", "2026-11-04 08:00"),
    ("5520", "CryptoX Exchange", "crypto", 2300.00, "flagged", "2026-11-04 02:45"),
    ("5520", "Amazon Retail", "ecommerce", 54.00, "refunded", "2026-11-05 11:30"),
    ("4242", "QuickMart Cash", "retail", 220.00, "declined", "2026-11-05 15:10"),
    ("8811", "Delta Airlines", "travel", 820.00, "approved", "2026-11-06 09:25"),
    ("1904", "Swiggy Food", "dining", 24.80, "refunded", "2026-11-06 20:15"),
]


class TransactionStore:
    """Simple parameterized SQL storage for payment transactions."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    card_last4 TEXT NOT NULL,
                    merchant TEXT NOT NULL,
                    category TEXT NOT NULL,
                    amount_usd REAL NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            count = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
            if count == 0:
                conn.executemany(
                    """
                    INSERT INTO transactions (card_last4, merchant, category, amount_usd, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    SEED_TRANSACTIONS,
                )

    def list_transactions(self, search: str = "", limit: int = 50) -> List[Dict]:
        with self._connect() as conn:
            if search:
                like = f"%{search}%"
                rows = conn.execute(
                    """
                    SELECT id, card_last4, merchant, category, amount_usd, status, created_at
                    FROM transactions
                    WHERE LOWER(merchant) LIKE ? OR LOWER(status) LIKE ? OR LOWER(category) LIKE ?
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (like, like, like, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, card_last4, merchant, category, amount_usd, status, created_at
                    FROM transactions
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
            return [dict(r) for r in rows]

    def add_transaction(
        self,
        card_last4: str,
        merchant: str,
        category: str,
        amount_usd: float,
        status: str,
        created_at: str,
    ) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO transactions (card_last4, merchant, category, amount_usd, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (card_last4, merchant, category, amount_usd, status, created_at),
            )
            return int(cur.lastrowid)

    def get_summary(self) -> Dict:
        rows = self.list_transactions(limit=500)
        total = len(rows)
        approved = sum(1 for r in rows if r["status"] == "approved")
        flagged = sum(1 for r in rows if r["status"] == "flagged")
        volume = round(sum(float(r["amount_usd"]) for r in rows), 2)
        return {
            "total_count": total,
            "approved_count": approved,
            "flagged_count": flagged,
            "total_volume_usd": volume,
        }
