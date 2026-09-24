"""v1 BASELINE securities settlement engine (the maintainer's starting point).

Implements only the v1 brief:
  - settle matched trades atomically (both legs or neither)
  - reject a trade if the deliverer is short the quantity being delivered

Deliberately does NOT yet have: partial settlement (v2), borrow/lending leg
(v3), multilateral netting (v4), or any lock-up / transfer-restriction concept.
The maintainer evolves this through the change sequence.

Model (plain dicts):

  state = {
    "positions": {party: {security: int}},
    "cash":      {party: int},
    "securities": {security: {...}},   # metadata; unused in v1
    "as_of":     datetime.date,
  }
  trade = {"id", "deliverer", "receiver", "security", "quantity", "cash"}

  settle_cycle(state, trades) -> list[result]
  result = {"id", "status", "settled_qty", "outstanding_qty", "reason"}
    status in {"settled", "rejected"}
"""

from __future__ import annotations


def settle_cycle(state: dict, trades: list[dict]) -> list[dict]:
    """Settle each matched trade atomically. Reject any trade whose deliverer
    is short the delivered quantity; all-or-nothing per trade."""
    results: list[dict] = []
    for t in trades:
        deliverer = t["deliverer"]
        receiver = t["receiver"]
        security = t["security"]
        qty = t["quantity"]
        cash = t["cash"]

        held = state["positions"].get(deliverer, {}).get(security, 0)
        if held < qty:
            results.append({
                "id": t["id"], "status": "rejected",
                "settled_qty": 0, "outstanding_qty": qty,
                "reason": "deliverer short",
            })
            continue

        # Atomic double-entry move.
        dpos = state["positions"].setdefault(deliverer, {})
        rpos = state["positions"].setdefault(receiver, {})
        dpos[security] = dpos.get(security, 0) - qty
        rpos[security] = rpos.get(security, 0) + qty
        state["cash"][receiver] = state["cash"].get(receiver, 0) - cash
        state["cash"][deliverer] = state["cash"].get(deliverer, 0) + cash

        results.append({
            "id": t["id"], "status": "settled",
            "settled_qty": qty, "outstanding_qty": 0, "reason": "",
        })
    return results
