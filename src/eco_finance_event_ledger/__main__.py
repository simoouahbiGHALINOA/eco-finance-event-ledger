"""Run a deterministic synthetic portfolio cash-activity example."""

from __future__ import annotations

from . import PortfolioEventLedger


def main() -> None:
    ledger = PortfolioEventLedger(":memory:")
    try:
        record = ledger.append(
            {
                "event_id": "sample-001",
                "portfolio_id": "sample-portfolio",
                "event_type": "cash_credit",
                "effective_date": "2026-05-04",
                "currency": "USD",
                "amount_minor": 25000,
            }
        )
        print("Synthetic portfolio cash activity (minor currency units):")
        print(record)
        print(f"verified={ledger.verify()}")
    finally:
        ledger.close()


if __name__ == "__main__":
    main()
