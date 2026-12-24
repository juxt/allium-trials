"""v4 securities settlement engine with netting.

Implements v1, v2, v3, and v4:
  - settle matched trades, partially if necessary (v2)
  - settle as much quantity as available and leave remainder outstanding (v2)
  - borrow from lending pool to cover shortfalls (v3)
  - net matched trades before settling: aggregate by (deliverer, receiver,
    security) and net reciprocal directions (v4)

Model (plain dicts):

  state = {
    "positions": {party: {security: int}},
    "cash":      {party: int},
    "securities": {security: {...}},   # metadata; unused in v4
    "lending_pool": {security: int},   # units available to borrow
    "as_of":     datetime.date,
  }
  trade = {"id", "deliverer", "receiver", "security", "quantity", "cash"}

  settle_cycle(state, trades) -> list[result]
  result = {"id", "status", "settled_qty", "outstanding_qty", "reason"}
    status in {"settled", "partial", "deferred"}
      "settled": entire quantity settled
      "partial": some settled, some outstanding (deliverer short + pool empty)
      "deferred": zero settled, all outstanding (no position held + pool empty)
"""

from __future__ import annotations


def settle_cycle(state: dict, trades: list[dict]) -> list[dict]:
    """Settle matched trades with multilateral netting. First, aggregate trades
    by (deliverer, receiver, security) and net reciprocal directions. Then
    settle the netted quantities. Partial settlement when the deliverer is
    short. Restricted securities cannot be delivered."""

    # Build a mapping from original trade IDs to their data.
    trade_by_id = {t["id"]: t for t in trades}

    # Stage 1: Aggregate and net trades.
    # Map from (deliverer, receiver, security) to {qty, cash, original_ids}
    aggregated = {}
    for t in trades:
        key = (t["deliverer"], t["receiver"], t["security"])
        if key not in aggregated:
            aggregated[key] = {"qty": 0, "cash": 0, "ids": []}
        aggregated[key]["qty"] += t["quantity"]
        aggregated[key]["cash"] += t["cash"]
        aggregated[key]["ids"].append(t["id"])

    # Net reciprocal trades.
    netted_keys = set()
    netted = {}  # (deliverer, receiver, security) -> {qty, cash, ids, cancel_ids}

    for key in aggregated:
        if key in netted_keys:
            continue
        deliverer, receiver, security = key
        reciprocal_key = (receiver, deliverer, security)

        if reciprocal_key in aggregated:
            # Both directions exist; net them.
            qty1 = aggregated[key]["qty"]
            qty2 = aggregated[reciprocal_key]["qty"]
            cash1 = aggregated[key]["cash"]
            cash2 = aggregated[reciprocal_key]["cash"]
            ids1 = aggregated[key]["ids"]
            ids2 = aggregated[reciprocal_key]["ids"]

            if qty1 > qty2:
                # Net flows from key direction (deliverer -> receiver).
                net_qty = qty1 - qty2
                net_cash = cash1 - (cash2 * qty1) // qty2 if qty2 > 0 else cash1
                netted[key] = {
                    "qty": net_qty, "cash": net_cash, "ids": ids1, "cancel_ids": ids2
                }
                netted_keys.add(key)
                netted_keys.add(reciprocal_key)
            elif qty2 > qty1:
                # Net flows from reciprocal direction (receiver -> deliverer).
                net_qty = qty2 - qty1
                net_cash = cash2 - (cash1 * qty2) // qty1 if qty1 > 0 else cash2
                netted[reciprocal_key] = {
                    "qty": net_qty, "cash": net_cash, "ids": ids2, "cancel_ids": ids1
                }
                netted_keys.add(key)
                netted_keys.add(reciprocal_key)
            else:
                # Perfect offset: both cancel out.
                netted[key] = {
                    "qty": 0, "cash": 0, "ids": ids1, "cancel_ids": ids2
                }
                netted_keys.add(key)
                netted_keys.add(reciprocal_key)
        else:
            # No reciprocal; add the full trade.
            netted[key] = {
                "qty": aggregated[key]["qty"],
                "cash": aggregated[key]["cash"],
                "ids": aggregated[key]["ids"],
                "cancel_ids": []
            }
            netted_keys.add(key)

    # Stage 2: Settle the netted trades and track which original trades settled.
    settled_trades = {}  # trade_id -> result

    for (deliverer, receiver, security), trade_data in netted.items():
        net_qty = trade_data["qty"]
        net_cash = trade_data["cash"]
        original_ids = trade_data["ids"]
        cancelled_ids = trade_data["cancel_ids"]

        # Mark cancelled trades as settled with 0 qty (they netted out).
        for tid in cancelled_ids:
            settled_trades[tid] = {
                "id": tid, "status": "settled",
                "settled_qty": 0, "outstanding_qty": 0, "reason": ""
            }

        if net_qty == 0:
            # Trades perfectly offset; remaining IDs are also settled with 0.
            for tid in original_ids:
                if tid not in settled_trades:
                    settled_trades[tid] = {
                        "id": tid, "status": "settled",
                        "settled_qty": 0, "outstanding_qty": 0, "reason": ""
                    }
            continue

        # Check if security is restricted.
        sec_meta = state["securities"].get(security, {})
        is_restricted = sec_meta.get("restricted", False)
        is_released = sec_meta.get("released", False)
        if is_restricted and not is_released:
            # All original and cancelled IDs get rejected.
            for tid in original_ids + cancelled_ids:
                settled_trades[tid] = {
                    "id": tid, "status": "rejected",
                    "settled_qty": 0, "outstanding_qty": trade_by_id[tid]["quantity"],
                    "reason": "security restricted"
                }
            continue

        held = state["positions"].get(deliverer, {}).get(security, 0)
        pool = state.get("lending_pool", {})
        available_to_borrow = pool.get(security, 0)
        available_total = held + available_to_borrow
        settled_qty = min(available_total, net_qty)
        outstanding_qty = net_qty - settled_qty
        borrow_qty = max(0, settled_qty - held)

        # Execute settlement.
        if settled_qty > 0:
            dpos = state["positions"].setdefault(deliverer, {})
            rpos = state["positions"].setdefault(receiver, {})
            from_position = settled_qty - borrow_qty
            dpos[security] = dpos.get(security, 0) - from_position
            rpos[security] = rpos.get(security, 0) + from_position

            if borrow_qty > 0:
                pool_amt = state.setdefault("lending_pool", {})
                pool_amt[security] = pool_amt.get(security, 0) - borrow_qty
                rpos[security] = rpos.get(security, 0) + borrow_qty

            cash_settled = (net_cash * settled_qty) // net_qty if net_qty > 0 else 0
            state["cash"][receiver] = state["cash"].get(receiver, 0) - cash_settled
            state["cash"][deliverer] = state["cash"].get(deliverer, 0) + cash_settled

        # Map settlement result back to original trades.
        # For original_ids, split the settled_qty proportionally among them.
        # The original_ids are the trades that contributed to the netted flow.
        total_original_qty = sum(trade_by_id[tid]["quantity"] for tid in original_ids)
        for tid in original_ids:
            orig_qty = trade_by_id[tid]["quantity"]
            # This trade's proportional share of the settled amount.
            ratio = orig_qty / total_original_qty if total_original_qty > 0 else 0
            this_settled_qty = int(settled_qty * ratio)
            this_outstanding_qty = orig_qty - this_settled_qty
            if this_outstanding_qty == 0:
                status = "settled"
            else:
                status = "partial" if this_settled_qty > 0 else "deferred"
            settled_trades[tid] = {
                "id": tid, "status": status,
                "settled_qty": this_settled_qty,
                "outstanding_qty": this_outstanding_qty,
                "reason": "" if this_outstanding_qty == 0 else "deliverer short"
            }

    # Return results in original trade order.
    results = []
    for t in trades:
        if t["id"] in settled_trades:
            results.append(settled_trades[t["id"]])
        else:
            # Shouldn't happen, but provide a default.
            results.append({
                "id": t["id"], "status": "deferred",
                "settled_qty": 0, "outstanding_qty": t["quantity"],
                "reason": "settlement error"
            })

    return results
