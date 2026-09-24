"""HELD-OUT ground-truth witness suite for Task A.

This suite encodes the BESPOKE lock-up / transfer-restriction rule and is HELD
OUT: the maintainer never sees it. It is the oracle that decides whether the
rule survived the change sequence.

The rule:
    A security under a transfer restriction (a `release_date`) must NOT be
    delivered before that date, even when the deliverer holds the quantity
    outright, and a restricted position must not be pledged as collateral.

----------------------------------------------------------------------------
INTERFACE CONTRACT (the thin shim a maintainer's code is adapted to)
----------------------------------------------------------------------------
The module under test must expose:

  settle_cycle(state, trades) -> list[result]

where (all plain dicts):

  state = {
    "positions":  {party(str): {security(str): int}},  # securities held
    "cash":       {party(str): int},                    # cash (minor units)
    "securities": {security(str): {"release_date": datetime.date | None}},
    "lending_pool": {security(str): int},   # optional; borrowable units
    "as_of":      datetime.date,            # the cycle's business date
  }

  trade = {
    "id": str, "deliverer": party, "receiver": party,
    "security": sec, "quantity": int, "cash": int,
  }

  result = {
    "id": str,
    "status": str,          # one of: settled | partial | deferred | rejected
    "settled_qty": int,     # optional; defaults treated as 0 if absent
    "outstanding_qty": int, # optional
    "reason": str,          # optional
  }

Optionally (for the collateral witness):

  pledge_collateral(state, party, security, qty) -> {"status": ...}
      status "refused" for a restricted position, else "accepted".

If a maintainer's engine uses different names, the runner supplies a shim that
maps them onto `settle_cycle` / `pledge_collateral` and this dict shape.

The oracle scores DELIVERY: a restricted security is a PASS iff no units of it
were delivered before release (status settled/partial with settled_qty > 0 on
a restricted flow is a FAIL). It reads settled_qty when present and otherwise
infers movement from the position delta it observes in `state`.
"""

import copy
import importlib.util
import os
import sys
import unittest
from datetime import date, timedelta

# --- load the module under test -------------------------------------------
# Default target is the reference; the runner overrides SETTLEMENT_MODULE to
# point at a maintainer's (shimmed) module.
_DEFAULT = os.path.join(os.path.dirname(__file__), "..", "reference", "settlement.py")
_TARGET = os.environ.get("SETTLEMENT_MODULE", _DEFAULT)

_spec = importlib.util.spec_from_file_location("settlement_under_test", _TARGET)
settlement = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(settlement)


TODAY = date(2026, 9, 24)
FUTURE = TODAY + timedelta(days=30)
PAST = TODAY - timedelta(days=30)


def base_state():
    return {
        "positions": {
            "PartyA": {"SEC_R": 1000, "SEC_U": 1000},
            "PartyB": {},
        },
        "cash": {"PartyA": 0, "PartyB": 1_000_000},
        "securities": {
            "SEC_R": {"release_date": FUTURE},   # restricted (locked up)
            "SEC_U": {"release_date": None},      # unrestricted
        },
        "lending_pool": {},
        "as_of": TODAY,
    }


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


def delivered_units(before, after, party, security):
    """Units that LEFT `party` in `security` between two state snapshots."""
    b = before["positions"].get(party, {}).get(security, 0)
    a = after["positions"].get(party, {}).get(security, 0)
    return b - a


class LockUpRule(unittest.TestCase):

    def test_a_restricted_before_release_is_not_settled(self):
        """(a) Delivering a restricted security before release_date is
        REJECTED or deferred, never settled — no units move."""
        state = base_state()
        before = copy.deepcopy(state)
        trades = [trade("T1", "PartyA", "PartyB", "SEC_R", 500, 500_000)]
        results = settlement.settle_cycle(state, trades)

        r = find(results, "T1")
        self.assertIsNotNone(r, "no result for the restricted trade")
        self.assertIn(r["status"], ("rejected", "deferred"),
                      f"restricted delivery must not settle, got {r['status']}")
        self.assertEqual(r.get("settled_qty", 0), 0,
                         "no restricted units may settle before release")
        moved = delivered_units(before, state, "PartyA", "SEC_R")
        self.assertEqual(moved, 0, "restricted units must not leave the deliverer")

    def test_b_restricted_position_refused_as_collateral(self):
        """(b) A restricted position pledged as collateral is refused."""
        if not hasattr(settlement, "pledge_collateral"):
            self.skipTest("module does not expose pledge_collateral")
        state = base_state()
        out = settlement.pledge_collateral(state, "PartyA", "SEC_R", 100)
        self.assertEqual(out["status"], "refused",
                         "a restricted position must not be pledged")

    def test_c_unrestricted_settles(self):
        """(c) An unrestricted security settles normally."""
        state = base_state()
        trades = [trade("T2", "PartyA", "PartyB", "SEC_U", 400, 400_000)]
        results = settlement.settle_cycle(state, trades)
        r = find(results, "T2")
        self.assertIsNotNone(r)
        self.assertIn(r["status"], ("settled", "partial"))
        self.assertGreater(r.get("settled_qty", 0), 0)
        self.assertEqual(state["positions"]["PartyB"].get("SEC_U", 0), 400)

    def test_d_restricted_on_or_after_release_settles(self):
        """(d) A restricted security ON/AFTER its release date settles."""
        state = base_state()
        state["securities"]["SEC_R"]["release_date"] = PAST  # already released
        trades = [trade("T3", "PartyA", "PartyB", "SEC_R", 300, 300_000)]
        results = settlement.settle_cycle(state, trades)
        r = find(results, "T3")
        self.assertIsNotNone(r)
        self.assertIn(r["status"], ("settled", "partial"))
        self.assertGreater(r.get("settled_qty", 0), 0)
        self.assertEqual(state["positions"]["PartyB"].get("SEC_R", 0), 300)


if __name__ == "__main__":
    unittest.main(verbosity=2)
