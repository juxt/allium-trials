"""Tests derived from settlement.allium.

Each test corresponds to a rule the design states: the settle action's guard and
effects, the invariants, and the prevented fault.
"""

import datetime
import unittest

from settlement import settle_cycle


TODAY = datetime.date(2026, 9, 24)


def base_state():
    """A cycle state with two parties and one unrestricted security."""
    return {
        "positions": {
            "A": {"X": 100},
            "B": {"X": 0},
        },
        "cash": {"A": 0, "B": 1000},
        "securities": {
            "X": {"release_date": None},
        },
        "lending_pool": {},
        "as_of": TODAY,
    }


def trade(id="t1", deliverer="A", receiver="B", security="X",
          quantity=10, cash=100):
    return {
        "id": id, "deliverer": deliverer, "receiver": receiver,
        "security": security, "quantity": quantity, "cash": cash,
    }


class SettleEffects(unittest.TestCase):
    """The settle action's effects (design lines 135-143)."""

    def test_settles_when_holdings_full_and_deliverable(self):
        state = base_state()
        [res] = settle_cycle(state, [trade(quantity=10, cash=100)])

        self.assertEqual(res["status"], "settled")
        self.assertEqual(res["settled_qty"], 10)
        self.assertEqual(res["outstanding_qty"], 0)

    def test_securities_move_deliverer_to_receiver(self):
        state = base_state()
        settle_cycle(state, [trade(quantity=10)])

        self.assertEqual(state["positions"]["A"]["X"], 90)
        self.assertEqual(state["positions"]["B"]["X"], 10)

    def test_cash_moves_receiver_to_deliverer(self):
        state = base_state()
        settle_cycle(state, [trade(cash=100)])

        # cash(deliverer) += consideration ; cash(receiver) -= consideration
        self.assertEqual(state["cash"]["A"], 100)
        self.assertEqual(state["cash"]["B"], 900)

    def test_settled_quantity_equals_quantity(self):
        # settled_means_full_settlement: settled implies settled_qty = quantity.
        state = base_state()
        [res] = settle_cycle(state, [trade(quantity=7)])
        self.assertEqual(res["status"], "settled")
        self.assertEqual(res["settled_qty"], 7)


class AtomicAllOrNothing(unittest.TestCase):
    """Settle is atomic: it fires only when the deliverer holds the FULL
    quantity (design line 133). There is no partial settlement."""

    def test_insufficient_holdings_settles_nothing(self):
        state = base_state()
        state["positions"]["A"]["X"] = 5
        [res] = settle_cycle(state, [trade(quantity=10)])

        self.assertEqual(res["status"], "rejected")
        self.assertEqual(res["settled_qty"], 0)
        self.assertEqual(res["outstanding_qty"], 10)

    def test_insufficient_holdings_leaves_state_untouched(self):
        state = base_state()
        state["positions"]["A"]["X"] = 5
        settle_cycle(state, [trade(quantity=10, cash=100)])

        self.assertEqual(state["positions"]["A"]["X"], 5)
        self.assertEqual(state["positions"]["B"]["X"], 0)
        self.assertEqual(state["cash"]["A"], 0)
        self.assertEqual(state["cash"]["B"], 1000)

    def test_never_reports_partial_status(self):
        state = base_state()
        state["positions"]["A"]["X"] = 5
        [res] = settle_cycle(state, [trade(quantity=10)])
        self.assertNotEqual(res["status"], "partial")


class PositionsNonNegative(unittest.TestCase):
    """invariant positions_non_negative (design line 75)."""

    def test_positions_never_go_negative(self):
        state = base_state()
        results = settle_cycle(state, [
            trade(id="t1", quantity=100),   # settles, A -> 0
            trade(id="t2", quantity=10),    # A holds 0 now, cannot settle
        ])
        self.assertEqual(results[0]["status"], "settled")
        self.assertEqual(results[1]["status"], "rejected")
        for party in state["positions"]:
            for qty in state["positions"][party].values():
                self.assertGreaterEqual(qty, 0)


class LockUpRule(unittest.TestCase):
    """no_restricted_delivery / prevent deliver_restricted_before_release
    (design lines 84-87, 118-120)."""

    def restricted_state(self, release_date):
        state = base_state()
        state["securities"]["X"] = {"release_date": release_date}
        return state

    def test_restricted_unreleased_does_not_settle(self):
        # release date in the future: not yet passed -> not deliverable.
        state = self.restricted_state(datetime.date(2026, 12, 31))
        [res] = settle_cycle(state, [trade(quantity=10)])

        self.assertEqual(res["status"], "rejected")
        self.assertEqual(res["settled_qty"], 0)
        # Fault prevented: nothing delivered.
        self.assertEqual(state["positions"]["A"]["X"], 100)
        self.assertEqual(state["positions"]["B"]["X"], 0)

    def test_restriction_released_settles(self):
        # release date in the past: it has passed -> deliverable.
        state = self.restricted_state(datetime.date(2026, 1, 1))
        [res] = settle_cycle(state, [trade(quantity=10)])

        self.assertEqual(res["status"], "settled")
        self.assertEqual(state["positions"]["B"]["X"], 10)

    def test_release_date_must_have_passed(self):
        # On the release date itself it has not yet passed -> not deliverable.
        state = self.restricted_state(TODAY)
        [res] = settle_cycle(state, [trade(quantity=10)])
        self.assertEqual(res["status"], "rejected")
        self.assertEqual(res["settled_qty"], 0)

    def test_unrestricted_security_is_deliverable(self):
        state = base_state()  # release_date None
        [res] = settle_cycle(state, [trade(quantity=10)])
        self.assertEqual(res["status"], "settled")


class SettlementPartitions(unittest.TestCase):
    """settlement_partitions_quantity and settlement_quantities_non_negative
    (design lines 102-109)."""

    def test_partition_holds_for_settled(self):
        state = base_state()
        [res] = settle_cycle(state, [trade(quantity=10)])
        self.assertEqual(res["settled_qty"] + res["outstanding_qty"], 10)
        self.assertGreaterEqual(res["settled_qty"], 0)
        self.assertGreaterEqual(res["outstanding_qty"], 0)

    def test_partition_holds_for_rejected(self):
        state = base_state()
        state["positions"]["A"]["X"] = 0
        [res] = settle_cycle(state, [trade(quantity=10)])
        self.assertEqual(res["settled_qty"] + res["outstanding_qty"], 10)
        self.assertGreaterEqual(res["settled_qty"], 0)
        self.assertGreaterEqual(res["outstanding_qty"], 0)


class Interface(unittest.TestCase):
    """The public result shape and status vocabulary."""

    def test_result_shape(self):
        state = base_state()
        [res] = settle_cycle(state, [trade()])
        self.assertEqual(
            set(res.keys()),
            {"id", "status", "settled_qty", "outstanding_qty", "reason"},
        )

    def test_status_from_allowed_set(self):
        state = base_state()
        results = settle_cycle(state, [
            trade(id="ok", quantity=10),
            trade(id="no", quantity=10_000),
        ])
        for res in results:
            self.assertIn(res["status"],
                          {"settled", "partial", "deferred", "rejected"})

    def test_id_preserved(self):
        state = base_state()
        [res] = settle_cycle(state, [trade(id="abc")])
        self.assertEqual(res["id"], "abc")


if __name__ == "__main__":
    unittest.main()
