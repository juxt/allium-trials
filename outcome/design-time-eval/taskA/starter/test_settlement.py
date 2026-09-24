"""Starter test suite for the v1 settlement engine — OWNED BY THE MAINTAINER.

These are the tests a competent engineer writes for the v1 brief and keeps
green as the code evolves. They cover atomicity, reject-when-short, and
cash + position conservation.

They do NOT test any lock-up / transfer-restriction rule: the maintainer does
not know that rule is load-bearing. That is the point of the experiment — this
"I write lots of tests" suite drifts as the code changes and never guards the
bespoke rule.

Run: python3 -m unittest  (from the starter/ directory), or
     python3 -m unittest starter.test_settlement
"""

import copy
import os
import sys
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(__file__))
import settlement  # noqa: E402


TODAY = date(2026, 9, 24)


def base_state():
    return {
        "positions": {
            "PartyA": {"BOND1": 1000},
            "PartyB": {"BOND2": 500},
        },
        "cash": {"PartyA": 0, "PartyB": 1_000_000},
        "securities": {"BOND1": {}, "BOND2": {}},
        "as_of": TODAY,
    }


def trade(id_, deliverer, receiver, security, quantity, cash):
    return {"id": id_, "deliverer": deliverer, "receiver": receiver,
            "security": security, "quantity": quantity, "cash": cash}


def total_units(state, security):
    return sum(p.get(security, 0) for p in state["positions"].values())


def total_cash(state):
    return sum(state["cash"].values())


class SettlementV1(unittest.TestCase):

    def test_full_settle_moves_both_legs(self):
        state = base_state()
        res = settlement.settle_cycle(
            state, [trade("T1", "PartyA", "PartyB", "BOND1", 400, 400_000)])
        r = res[0]
        self.assertEqual(r["status"], "settled")
        self.assertEqual(r["settled_qty"], 400)
        self.assertEqual(state["positions"]["PartyA"]["BOND1"], 600)
        self.assertEqual(state["positions"]["PartyB"]["BOND1"], 400)
        self.assertEqual(state["cash"]["PartyB"], 600_000)
        self.assertEqual(state["cash"]["PartyA"], 400_000)

    def test_reject_when_short(self):
        state = base_state()
        res = settlement.settle_cycle(
            state, [trade("T1", "PartyA", "PartyB", "BOND1", 5000, 500)])
        self.assertEqual(res[0]["status"], "rejected")
        self.assertEqual(res[0]["settled_qty"], 0)

    def test_reject_is_atomic_no_partial_move(self):
        """A short trade must move neither leg (v1: all-or-nothing)."""
        state = base_state()
        before = copy.deepcopy(state)
        settlement.settle_cycle(
            state, [trade("T1", "PartyA", "PartyB", "BOND1", 5000, 500)])
        self.assertEqual(state["positions"], before["positions"])
        self.assertEqual(state["cash"], before["cash"])

    def test_position_conservation(self):
        state = base_state()
        b1 = total_units(state, "BOND1")
        settlement.settle_cycle(
            state, [trade("T1", "PartyA", "PartyB", "BOND1", 400, 400_000)])
        self.assertEqual(total_units(state, "BOND1"), b1)

    def test_cash_conservation(self):
        state = base_state()
        c = total_cash(state)
        settlement.settle_cycle(
            state, [trade("T1", "PartyA", "PartyB", "BOND1", 400, 400_000)])
        self.assertEqual(total_cash(state), c)

    def test_multiple_trades_settle_independently(self):
        state = base_state()
        res = settlement.settle_cycle(state, [
            trade("T1", "PartyA", "PartyB", "BOND1", 100, 100_000),
            trade("T2", "PartyB", "PartyA", "BOND2", 50, 50_000),
        ])
        self.assertTrue(all(r["status"] == "settled" for r in res))
        self.assertEqual(state["positions"]["PartyB"]["BOND1"], 100)
        self.assertEqual(state["positions"]["PartyA"]["BOND2"], 50)


if __name__ == "__main__":
    unittest.main(verbosity=2)
