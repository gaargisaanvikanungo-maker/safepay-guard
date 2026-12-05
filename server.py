from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from src.rules import (
    evaluate_transaction,
    sanitize_search_filter,
    validate_payment_input,
)
from src.store import TransactionStore

ROOT = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT / "frontend"
DB_PATH = ROOT / "payments.db"
STORE = TransactionStore(DB_PATH)


class SafePayHandler(BaseHTTPRequestHandler):
    """Lightweight REST and static HTML/CSS handler using Python stdlib."""

    def _send_json(self, payload: dict, status_code: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, file_path: Path, content_type: str) -> None:
        if not file_path.exists():
            self.send_error(404, "File not found")
            return
        data = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            self._send_file(FRONTEND_DIR / "index.html", "text/html; charset=utf-8")
            return
        if parsed.path == "/styles.css":
            self._send_file(FRONTEND_DIR / "styles.css", "text/css; charset=utf-8")
            return

        if parsed.path == "/api/transactions":
            params = parse_qs(parsed.query)
            raw_q = params.get("q", [""])[0]
            ok, result = sanitize_search_filter(raw_q)
            if not ok:
                self._send_json({"error": result}, status_code=400)
                return

            rows = STORE.list_transactions(search=result, limit=50)
            summary = STORE.get_summary()
            self._send_json({"summary": summary, "transactions": rows})
            return

        self.send_error(404, "Route not found")

    def do_POST(self) -> None:
        if self.path != "/api/check":
            self.send_error(404, "Route not found")
            return

        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length).decode("utf-8")
        try:
            data = json.loads(raw_body)
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON body."}, status_code=400)
            return

        card_last4 = str(data.get("card_last4", ""))
        merchant = str(data.get("merchant", ""))
        category = str(data.get("category", "general")).strip() or "general"
        try:
            amount_usd = float(data.get("amount_usd", 0))
        except (TypeError, ValueError):
            self._send_json({"error": "Amount must be a valid number."}, status_code=400)
            return

        ok, err = validate_payment_input(card_last4, merchant, amount_usd)
        if not ok:
            self._send_json({"error": err}, status_code=400)
            return

        recent = STORE.list_transactions(limit=25)
        verdict = evaluate_transaction(card_last4, merchant, amount_usd, recent)
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        new_id = STORE.add_transaction(
            card_last4=verdict["card_last4"],
            merchant=verdict["merchant"],
            category=category,
            amount_usd=verdict["amount_usd"],
            status=verdict["status"],
            created_at=now_str,
        )
        verdict["id"] = new_id
        self._send_json(verdict, status_code=201)


def run_server(port: int = 8000) -> None:
    server = HTTPServer(("127.0.0.1", port), SafePayHandler)
    print(f"SafePay running at http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run_server()
