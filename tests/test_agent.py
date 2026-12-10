"""Unit tests for PegWatch — no network access, fixtures only.

Run:  python3 -m unittest discover -s tests -v
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pegwatch.agent import PaperLedger, grade_premium, premium_pct, worst_grade


class TestPremiumMath(unittest.TestCase):
    def test_premium_positive(self):
        self.assertAlmostEqual(premium_pct(345.60, 345.27), 0.0956, places=3)

    def test_premium_negative(self):
        self.assertAlmostEqual(premium_pct(100.0, 102.0), -1.9608, places=3)

    def test_premium_zero(self):
        self.assertEqual(premium_pct(50.0, 50.0), 0.0)


class TestGrading(unittest.TestCase):
    def test_normal(self):
        grade, flags = grade_premium(0.10, 1_000_000)
        self.assertEqual(grade, "NORMAL")

    def test_watch_band(self):
        grade, _ = grade_premium(0.50, 1_000_000)
        self.assertEqual(grade, "WATCH")

    def test_alert_band(self):
        grade, flags = grade_premium(1.20, 1_000_000)
        self.assertEqual(grade, "ALERT")
        self.assertIn("premium", flags)

    def test_discount_flag(self):
        grade, flags = grade_premium(-1.20, 1_000_000)
        self.assertEqual(grade, "ALERT")
        self.assertIn("discount", flags)

    def test_peg_break(self):
        grade, _ = grade_premium(3.5, 1_000_000)
        self.assertEqual(grade, "PEG_BREAK")

    def test_thin_liquidity_caps_grade(self):
        # A 3% premium on $10k volume must NOT shout ALERT/PEG_BREAK.
        grade, flags = grade_premium(3.0, 10_000)
        self.assertEqual(grade, "WATCH")
        self.assertIn("thin_liquidity", flags)

    def test_worst_grade(self):
        self.assertEqual(worst_grade(["NORMAL", "WATCH", "ALERT"]), "ALERT")
        self.assertEqual(worst_grade([]), "NORMAL")


class TestPaperLedger(unittest.TestCase):
    def _scan(self, asset_grade, premium, ref=100.0, when="2026-12-10T00:00:00Z"):
        return {
            "scanned_at": when,
            "assets": [
                {
                    "asset": "Apple",
                    "symbol": "AAPL",
                    "reference_price_usd": ref,
                    "grade": asset_grade,
                    "issuers": [
                        {"coin_id": "apple-xstock", "price_usd": ref * (1 + premium / 100.0),
                         "premium_pct": premium}
                    ],
                }
            ],
        }

    def test_single_scan_opens_but_never_closes_profit(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = PaperLedger(os.path.join(tmp, "ledger.json"))
            summary = ledger.update(self._scan("ALERT", -1.0))
            self.assertEqual(summary["open_count"], 1)
            self.assertEqual(summary["closed_count"], 0)
            self.assertEqual(summary["total_closed_paper_pnl_usd"], 0)

    def test_window_closes_when_premium_reverts(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = PaperLedger(os.path.join(tmp, "ledger.json"))
            ledger.update(self._scan("ALERT", -1.0, when="2026-12-10T00:00:00Z"))
            # Entry at $99 (1% discount on $100 ref). Later scan: ref still $100,
            # premium reverted to 0.10% -> window closes, paper P&L = 1000*(100/99-1).
            summary = ledger.update(self._scan("NORMAL", 0.10, when="2026-12-10T01:00:00Z"))
            self.assertEqual(summary["open_count"], 0)
            self.assertEqual(summary["closed_count"], 1)
            self.assertAlmostEqual(summary["total_closed_paper_pnl_usd"], 10.10, places=1)

    def test_no_duplicate_open_windows(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = PaperLedger(os.path.join(tmp, "ledger.json"))
            ledger.update(self._scan("ALERT", -1.0))
            summary = ledger.update(self._scan("ALERT", -1.5, when="2026-12-10T01:00:00Z"))
            self.assertEqual(summary["open_count"], 1)


if __name__ == "__main__":
    unittest.main()
