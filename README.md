# eco-finance-event-ledger

An append-only SQLite ledger for synthetic portfolio cash activity, with deterministic SHA-256 chain verification.

## What it does

`PortfolioEventLedger` accepts only documented `cash_credit` and `cash_debit` events. It validates IDs, ISO effective dates, three-letter currency codes, and positive integer minor-unit amounts; rejects extra fields and duplicate event IDs; and links each canonical JSON row to the previous row's digest. `verify()` checks row ordering, event identity, canonical payloads, and every digest.

The CLI uses an in-memory database and prints a synthetic sample. For durable local storage, construct `PortfolioEventLedger("portfolio-events.sqlite")`. The hash chain is an integrity check, not a substitute for access controls or an externally anchored audit system.

This tool records portfolio operations only: it does not make trades or payments, accept payment credentials, or provide individualized financial advice.

## Run and validate

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -e '.[dev]'
.venv\Scripts\python -m eco_finance_event_ledger
.venv\Scripts\python -m unittest discover -s tests -v
.venv\Scripts\ruff check .
.venv\Scripts\python -m compileall -q src tests
```

See [architecture](docs/architecture.md) and the [project overview](docs/index.html).
