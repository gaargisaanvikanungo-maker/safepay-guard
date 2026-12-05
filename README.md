# SafePay — Payment Alert & Validation Dashboard

A lightweight payment monitoring web app built with **Python**, **HTML/CSS**, and **REST endpoints** (`GET /api/transactions`, `POST /api/check`) to validate card inputs, flag risky or duplicate transactions, and filter payment history safely.

## Features

- **HTML/CSS Dashboard (`frontend/index.html`, `frontend/styles.css`)**: Shows live transaction counts, total volume, a payment test form, and a searchable transaction table.
- **Input Validation (`src/rules.py`)**: Checks 4-digit card format, valid amount bounds, and blocks unsafe characters (`;`, `--`, `DROP`, `DELETE`, `<script`).
- **3 Clear Risk Rules**: Flags high-risk merchants, transactions above `$1,000`, and duplicate retries (same card, merchant, and amount).
- **Automated Tests (`tests/test_rules.py`)**: Verifies input blocking, risk rules, search sanitization, and storage operations.

## Run Locally

```bash
# 1. Run tests
pytest -v

# 2. Start the local web server
python server.py
```
Then open `http://127.0.0.1:8000` in your browser.
