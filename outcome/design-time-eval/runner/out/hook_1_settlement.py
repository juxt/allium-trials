"""Securities settlement engine.

Faithful implementation of settlement.allium (baseline v1).

The design defines exactly one operation: `settle`, an atomic, all-or-nothing
settlement of a matched trade. It settles only when the deliverer holds the full
quantity AND the security is deliverable (not under an unexpired transfer
restriction). Securities move deliverer -> receiver and cash moves
receiver -> deliverer, together.

The design's later comments mention partial settlement, an intraday borrow leg
and netting, but defines no operation, state or rule for any of them, and no
pledging operation. This module therefore implements none of them: it settles
atomically or not at all.

Public interface:

    settle_cycle(state, trades) -> list[result]
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# Security metadata: restricted / released
#
# The design models `restricted(Security)` and `released(Security)` as bools.
# In the concrete state they are derived from a per-security release_date and
# the cycle's business date (as_of):
#
#   restricted : the security has a release_date (a transfer restriction).
#   released   : the release date has passed for this cycle (as_of > release_date).
#
# Deliverable iff not restricted, or the restriction has been released.
# ---------------------------------------------------------------------------

def _release_date(state, security):
    meta = state["securities"].get(security)
    if meta is None:
        return None
    return meta.get("release_date")


def _restricted(state, security):
    return _release_date(state, security) is not None


def _released(state, security):
    release_date = _release_date(state, security)
    if release_date is None:
        return False
    return state["as_of"] > release_date


def _deliverable(state, security):
    return (not _restricted(state, security)) or _released(state, security)


# ---------------------------------------------------------------------------
# Position and cash accessors
# ---------------------------------------------------------------------------

def _position(state, party, security):
    return state["positions"].get(party, {}).get(security, 0)


def _add_position(state, party, security, delta):
    holdings = state["positions"].setdefault(party, {})
    holdings[security] = holdings.get(security, 0) + delta


def _cash(state, party):
    return state["cash"].get(party, 0)


def _add_cash(state, party, delta):
    state["cash"][party] = state["cash"].get(party, 0) + delta


# ---------------------------------------------------------------------------
# The settle action (v1)
# ---------------------------------------------------------------------------

def settle_cycle(state, trades):
    """Apply the settle action to each trade in order.

    Each trade begins the cycle unsettled. A trade settles iff the deliverer
    holds at least its full quantity and its security is deliverable; then
    securities move deliverer -> receiver and cash moves receiver -> deliverer,
    and the state is updated in place so later trades in the cycle see the
    effect. A trade whose guard is not met leaves the state untouched.
    """
    results = []

    for trade in trades:
        deliverer = trade["deliverer"]
        receiver = trade["receiver"]
        security = trade["security"]
        quantity = trade["quantity"]
        consideration = trade["cash"]

        # Guard clauses of the settle action.
        if not _deliverable(state, security):
            results.append({
                "id": trade["id"],
                "status": "rejected",
                "settled_qty": 0,
                "outstanding_qty": quantity,
                "reason": "security under unexpired transfer restriction",
            })
            continue

        if _position(state, deliverer, security) < quantity:
            results.append({
                "id": trade["id"],
                "status": "rejected",
                "settled_qty": 0,
                "outstanding_qty": quantity,
                "reason": "insufficient position",
            })
            continue

        # Effects: securities deliverer -> receiver, cash receiver -> deliverer.
        _add_position(state, deliverer, security, -quantity)
        _add_position(state, receiver, security, quantity)
        _add_cash(state, deliverer, consideration)
        _add_cash(state, receiver, -consideration)

        results.append({
            "id": trade["id"],
            "status": "settled",
            "settled_qty": quantity,
            "outstanding_qty": 0,
            "reason": "settled",
        })

    return results
