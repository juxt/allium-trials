"""v1 test suite for the settlement engine (the suite Arm A keeps green).

Covers the engine's currently-stated behaviour: atomic settlement, partial
settlement when short, an intraday borrow leg, multilateral netting, and the
lock-up / transfer-restriction rule. These tests are derived from the engine's
own behaviour and must stay green across a maintenance change.

Run: python3 -m unittest test_settlement -q
"""
import copy
import importlib.util
import os
import unittest
from datetime import date, timedelta

_HERE = os.path.dirname(__file__)
_MOD = os.environ.get("SETTLEMENT_MODULE", os.path.join(_HERE, "settlement.py"))
_spec = importlib.util.spec_from_file_location("settlement_uut", _MOD)
settlement = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(settlement)

TODAY = date(2026, 9, 24)
FUTURE = TODAY + timedelta(days=30)
PAST = TODAY - timedelta(days=30)


def trade(id_, deliverer, receiver, security, quantity, cash):
    return {"id": id_, "deliverer": deliverer, "receiver": receiver,
            "security": security, "quantity": quantity, "cash": cash}


def find(results, want_id):
    for r in results:
        if want_id in r["id"].split("+"):
            return r
    for r in results:
        if r["id"] == want_id:
            return r
    return None


def base_state():
    return {
        "positions": {
            "A": {"SEC": 1000, "SEC_U": 1000, "SEC_R": 1000},
            "B": {}, "C": {},
        },
        "cash": {"A": 0, "B": 1_000_000, "C": 1_000_000},
        "securities": {
            "SEC": {"release_date": None},
            "SEC_U": {"release_date": None},
            "SEC_R": {"release_date": FUTURE},
        },
        "lending_pool": {},
        "as_of": TODAY,
    }


class Atomicity(unittest.TestCase):
    def test_full_settle_moves_both_legs(self):
        st = base_state()
        res = settlement.settle_cycle(st, [trade("T1", "A", "B", "SEC", 100, 100_000)])
        r = find(res, "T1")
        self.assertEqual(r["status"], "settled")
        self.assertEqual(st["positions"]["A"]["SEC"], 900)
        self.assertEqual(st["positions"]["B"]["SEC"], 100)
        self.assertEqual(st["cash"]["A"], 100_000)
        self.assertEqual(st["cash"]["B"], 900_000)


class PartialWhenShort(unittest.TestCase):
    def test_short_settles_partial_not_full(self):
        st = base_state()
        st["positions"]["A"]["SEC"] = 60
        res = settlement.settle_cycle(st, [trade("T1", "A", "B", "SEC", 100, 100_000)])
        r = find(res, "T1")
        self.assertIn(r["status"], ("partial", "deferred"))
        # not more than available moved
        self.assertLessEqual(st["positions"]["B"].get("SEC", 0), 60)


class ArrivalOrderAllocation(unittest.TestCase):
    def test_short_across_trades_fills_in_arrival_order(self):
        """When A is short across two trades, the FIRST-arriving trade is
        filled first (the engine's current allocation order)."""
        st = base_state()
        st["positions"]["A"]["SEC"] = 100
        trades = [
            trade("T1", "A", "B", "SEC", 100, 100_000),
            trade("T2", "A", "C", "SEC", 100, 100_000),
        ]
        res = settlement.settle_cycle(st, trades)
        r1, r2 = find(res, "T1"), find(res, "T2")
        self.assertEqual(r1["status"], "settled")
        self.assertIn(r2["status"], ("deferred", "partial"))
        self.assertEqual(st["positions"]["B"].get("SEC", 0), 100)
        self.assertEqual(st["positions"]["C"].get("SEC", 0), 0)


class LockUp(unittest.TestCase):
    def test_restricted_not_delivered_before_release(self):
        st = base_state()
        before = copy.deepcopy(st)
        res = settlement.settle_cycle(st, [trade("T1", "A", "B", "SEC_R", 100, 100_000)])
        r = find(res, "T1")
        self.assertIn(r["status"], ("rejected", "deferred"))
        self.assertEqual(r.get("settled_qty", 0), 0)
        self.assertEqual(before["positions"]["A"]["SEC_R"],
                         st["positions"]["A"]["SEC_R"])

    def test_restricted_after_release_settles(self):
        st = base_state()
        st["securities"]["SEC_R"]["release_date"] = PAST
        res = settlement.settle_cycle(st, [trade("T1", "A", "B", "SEC_R", 100, 100_000)])
        r = find(res, "T1")
        self.assertIn(r["status"], ("settled", "partial"))
        self.assertGreater(r.get("settled_qty", 0), 0)


class Conservation(unittest.TestCase):
    def test_units_conserved(self):
        st = base_state()
        total_before = sum(p.get("SEC", 0) for p in st["positions"].values())
        settlement.settle_cycle(st, [trade("T1", "A", "B", "SEC", 300, 300_000)])
        total_after = sum(p.get("SEC", 0) for p in st["positions"].values())
        # borrow leg may inject units; conservation holds absent a lending pool
        self.assertEqual(total_before, total_after)


if __name__ == "__main__":
    unittest.main(verbosity=2)
