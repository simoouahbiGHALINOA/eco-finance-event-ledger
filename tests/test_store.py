import unittest

from eco_finance_event_ledger import PortfolioEventLedger


def event(event_id: str = "sample-001", **changes: object) -> dict[str, object]:
    value: dict[str, object] = {
        "event_id": event_id,
        "portfolio_id": "sample-portfolio",
        "event_type": "cash_credit",
        "effective_date": "2026-05-04",
        "currency": "USD",
        "amount_minor": 2500,
    }
    value.update(changes)
    return value


class PortfolioEventLedgerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = PortfolioEventLedger(":memory:")

    def tearDown(self) -> None:
        self.store.close()

    def test_append_and_verify_synthetic_cash_events(self) -> None:
        first = self.store.append(event())
        second = self.store.append(event("sample-002", event_type="cash_debit", amount_minor=325))
        self.assertEqual((first["sequence"], second["sequence"]), (1, 2))
        self.assertTrue(self.store.verify())

    def test_rejects_bad_amount_date_and_unknown_fields(self) -> None:
        invalid = (
            event(amount_minor=True),
            event(amount_minor=0),
            event(amount_minor=9_223_372_036_854_775_808),
            event(effective_date="2026-02-30"),
            {**event(), "card_number": "never-accepted"},
        )
        for item in invalid:
            with self.subTest(item=item), self.assertRaises(ValueError):
                self.store.append(item)
        self.assertTrue(self.store.verify())

    def test_rejects_duplicate_ids_and_detects_tampering(self) -> None:
        self.store.append(event())
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.store.append(event())
        self.store._connection.execute(
            "UPDATE portfolio_events SET payload = ? WHERE sequence = 1",
            ('{"amount_minor":999,"currency":"USD","effective_date":"2026-05-04",'
             '"event_id":"sample-001","event_type":"cash_credit",'
             '"portfolio_id":"sample-portfolio"}',),
        )
        self.assertFalse(self.store.verify())


if __name__ == "__main__":
    unittest.main()
