"""Append-only ledger for synthetic portfolio cash activity."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import date
from pathlib import Path
from threading import RLock

_CURRENCY = re.compile(r"[A-Z]{3}\Z")
_EVENT_TYPES = {"cash_credit", "cash_debit"}
_FIELDS = {"event_id", "portfolio_id", "event_type", "effective_date", "currency", "amount_minor"}


class PortfolioEventLedger:
    """Persist validated cash activity and verify its append-only digest chain."""

    def __init__(self, database: str | Path) -> None:
        self._connection = sqlite3.connect(str(database))
        self._connection.execute(
            "CREATE TABLE IF NOT EXISTS portfolio_events "
            "(sequence INTEGER PRIMARY KEY, event_id TEXT UNIQUE NOT NULL, "
            "payload TEXT NOT NULL, digest TEXT NOT NULL)"
        )
        self._connection.commit()
        self._lock = RLock()

    def append(self, event: dict[str, object]) -> dict[str, object]:
        normalized = _validate_event(event)
        encoded = json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        with self._lock:
            connection = self._connection
            try:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute(
                    "SELECT sequence, digest FROM portfolio_events ORDER BY sequence DESC LIMIT 1"
                ).fetchone()
                sequence = 1 if row is None else row[0] + 1
                previous = "0" * 64 if row is None else row[1]
                digest = hashlib.sha256(f"{sequence}:{previous}:{encoded}".encode()).hexdigest()
                connection.execute(
                    "INSERT INTO portfolio_events(sequence, event_id, payload, digest) "
                    "VALUES (?, ?, ?, ?)",
                    (sequence, normalized["event_id"], encoded, digest),
                )
                connection.commit()
            except sqlite3.IntegrityError as error:
                connection.rollback()
                raise ValueError(f"duplicate portfolio event id: {normalized['event_id']}") from error
            except Exception:
                connection.rollback()
                raise
        return {"sequence": sequence, "event": normalized, "digest": digest}

    def verify(self) -> bool:
        with self._lock:
            rows = self._connection.execute(
                "SELECT sequence, event_id, payload, digest FROM portfolio_events ORDER BY sequence"
            ).fetchall()
        previous = "0" * 64
        for expected_sequence, (sequence, event_id, payload, digest) in enumerate(rows, start=1):
            if sequence != expected_sequence:
                return False
            try:
                event = _validate_event(json.loads(payload))
            except (TypeError, ValueError, json.JSONDecodeError):
                return False
            if event["event_id"] != event_id:
                return False
            canonical = json.dumps(event, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            if payload != canonical:
                return False
            calculated = hashlib.sha256(
                f"{sequence}:{previous}:{canonical}".encode()
            ).hexdigest()
            if digest != calculated:
                return False
            previous = digest
        return True

    def close(self) -> None:
        with self._lock:
            self._connection.close()


def _validate_event(event: dict[str, object]) -> dict[str, object]:
    if not isinstance(event, dict) or set(event) != _FIELDS:
        raise ValueError("event must contain exactly the documented portfolio activity fields")
    event_id = event["event_id"]
    portfolio_id = event["portfolio_id"]
    event_type = event["event_type"]
    effective_date = event["effective_date"]
    currency = event["currency"]
    amount_minor = event["amount_minor"]
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event_id is required")
    if not isinstance(portfolio_id, str) or not portfolio_id.strip():
        raise ValueError("portfolio_id is required")
    if not isinstance(event_type, str) or event_type not in _EVENT_TYPES:
        raise ValueError("event_type must be cash_credit or cash_debit")
    if not isinstance(effective_date, str):
        raise ValueError("effective_date must be an ISO calendar date")
    try:
        parsed_date = date.fromisoformat(effective_date)
    except ValueError as error:
        raise ValueError("effective_date must be an ISO calendar date") from error
    if parsed_date.isoformat() != effective_date:
        raise ValueError("effective_date must use YYYY-MM-DD format")
    if not isinstance(currency, str) or _CURRENCY.fullmatch(currency) is None:
        raise ValueError("currency must be three uppercase ASCII letters")
    if (
        isinstance(amount_minor, bool)
        or not isinstance(amount_minor, int)
        or amount_minor <= 0
        or amount_minor > 9_223_372_036_854_775_807
    ):
        raise ValueError("amount_minor must be a positive signed 64-bit integer")
    return {
        "event_id": event_id.strip(),
        "portfolio_id": portfolio_id.strip(),
        "event_type": event_type,
        "effective_date": effective_date,
        "currency": currency,
        "amount_minor": amount_minor,
    }
