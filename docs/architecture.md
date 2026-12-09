# Architecture

## Event model and validation

`PortfolioEventLedger` stores only the documented event ID, portfolio ID, activity kind, effective date, currency, and positive integer minor-unit amount. Exact-key validation prevents accidental acceptance of credential or unrelated fields. Duplicate event IDs are constrained by SQLite.

## Append and verification

Each event is serialized as canonical sorted-key JSON and assigned a sequence number inside a SQLite write transaction. SHA-256 covers the sequence, prior digest, and payload. `verify()` checks contiguous sequence numbers, payload shape, event ID consistency, canonical encoding, and every digest link. The CLI uses SQLite `:memory:` for a repeatable synthetic example; a caller may pass a local file path for persistence.

## Security boundary

The chain detects individual row corruption but does not prevent an operator with full database access from rewriting the entire database and chain. Durable production audit would need access control, backups, and a separately protected digest anchor. The code has no broker, custodian, or payment integration.
