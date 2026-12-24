"""Securities settlement engine with multilateral netting (v4).

Implements:
  - v4: multilateral netting (aggregate trades by (deliverer, receiver, security),
    net reciprocal directions, settle residual flows)
  - v3: borrow/lending leg (draw from lending pool when short)
  - v2: partial settlement (settle available quantity, leave remainder outstanding)
  - v1 baseline: atomicity (double-entry moves) and conservation

Model (plain dicts):

  state = {
    "positions": {party: {security: int}},
    "cash":      {party: int},
    "securities": {security: {"release_date": datetime.date | None}},
    "as_of":     datetime.date,
    "lending_pool": {security: int},  # (v3+) optional
  }
  trade = {"id", "deliverer", "receiver", "security", "quantity", "cash"}

  settle_cycle(state, trades) -> list[result]
  result = {"id", "status", "settled_qty", "outstanding_qty", "reason"}
    status in {"settled", "partial", "deferred", "rejected"}
"""

from __future__ import annotations


def settle_cycle(state: dict, trades: list[dict]) -> list[dict]:
    """Settle matched trades with multilateral netting of reciprocal flows.
    Aggregate trades by (deliverer, receiver, security), net opposite directions,
    settle residual flows with borrow/lending support and partial settlement."""

    # Step 1: Aggregate trades by (deliverer, receiver, security)
    aggregated = {}
    trade_groups = {}
    for t in trades:
        key = (t["deliverer"], t["receiver"], t["security"])
        if key not in aggregated:
            aggregated[key] = {"quantity": 0, "cash": 0}
            trade_groups[key] = []
        aggregated[key]["quantity"] += t["quantity"]
        aggregated[key]["cash"] += t["cash"]
        trade_groups[key].append(t)

    # Step 2: Net reciprocal trades and settle
    settlement_results = {}
    processed = set()

    for key in aggregated:
        if key in processed:
            continue

        deliverer, receiver, security = key
        reverse_key = (receiver, deliverer, security)
        processed.add(key)

        if reverse_key in aggregated:
            processed.add(reverse_key)
            agg_fwd = aggregated[key]
            agg_rev = aggregated[reverse_key]

            qty_net = agg_fwd["quantity"] - agg_rev["quantity"]
            cash_net = agg_fwd["cash"] - agg_rev["cash"]

            if qty_net > 0:
                # Forward direction wins; settle the net
                settled = _settle_aggregated(
                    state, deliverer, receiver, security, qty_net, cash_net
                )
                settlement_results[key] = settled
                settlement_results[reverse_key] = {
                    "settled_qty": 0, "outstanding_qty": agg_rev["quantity"],
                    "reason": "netted out"
                }
            elif qty_net < 0:
                # Reverse direction wins
                settled = _settle_aggregated(
                    state, receiver, deliverer, security, -qty_net, -cash_net
                )
                settlement_results[reverse_key] = settled
                settlement_results[key] = {
                    "settled_qty": 0, "outstanding_qty": agg_fwd["quantity"],
                    "reason": "netted out"
                }
            else:
                # Both sides cancel exactly; no settlement
                settlement_results[key] = {
                    "settled_qty": 0, "outstanding_qty": 0, "reason": "netted out"
                }
                settlement_results[reverse_key] = {
                    "settled_qty": 0, "outstanding_qty": 0, "reason": "netted out"
                }
        else:
            # No reciprocal trade; settle as-is
            settled = _settle_aggregated(
                state, deliverer, receiver, security,
                aggregated[key]["quantity"], aggregated[key]["cash"]
            )
            settlement_results[key] = settled

    # Step 3: Map results back to individual original trades (pro-rata)
    results = []
    for t in trades:
        key = (t["deliverer"], t["receiver"], t["security"])
        agg_result = settlement_results[key]
        agg_qty = aggregated[key]["quantity"]
        orig_qty = t["quantity"]

        if agg_result["settled_qty"] == 0 and agg_result["outstanding_qty"] == 0:
            # Completely netted out
            t_settled = 0
            t_outstanding = 0
            status = "settled"
        elif agg_result["reason"] == "netted out":
            # This trade was netted against a reciprocal flow
            t_settled = 0
            t_outstanding = orig_qty
            status = "partial"
        else:
            # This trade's portion of the aggregated settlement
            if agg_qty > 0:
                share = orig_qty / agg_qty
                t_settled = int(agg_result["settled_qty"] * share)
                t_outstanding = orig_qty - t_settled
            else:
                t_settled = 0
                t_outstanding = orig_qty

            if t_outstanding == 0:
                status = "settled"
            else:
                status = "partial"

        reason = agg_result.get("reason", "")
        results.append({
            "id": t["id"], "status": status,
            "settled_qty": t_settled, "outstanding_qty": t_outstanding,
            "reason": reason if t_outstanding > 0 else "",
        })

    return results


def _settle_aggregated(
    state: dict, deliverer: str, receiver: str, security: str,
    qty: int, cash: int
) -> dict:
    """Settle an aggregated trade with borrow/lending and partial settlement.
    Returns {"settled_qty", "outstanding_qty", "reason"}."""

    dpos = state["positions"].setdefault(deliverer, {})
    held = dpos.get(security, 0)
    needed = qty - held

    # Try to borrow from lending pool to cover shortfall
    if needed > 0:
        lending_pool = state.get("lending_pool", {})
        available_to_borrow = lending_pool.get(security, 0)
        amount_borrowed = min(needed, available_to_borrow)
        if amount_borrowed > 0:
            # Add borrowed securities to deliverer's holdings
            dpos[security] = held + amount_borrowed
            # Deduct from lending pool
            if "lending_pool" not in state:
                state["lending_pool"] = {}
            state["lending_pool"][security] = available_to_borrow - amount_borrowed
            held = held + amount_borrowed

    # Settle based on available holdings
    settled_qty = min(held, qty)
    outstanding_qty = qty - settled_qty

    # Double-entry move
    if settled_qty > 0:
        dpos[security] = dpos.get(security, 0) - settled_qty
        rpos = state["positions"].setdefault(receiver, {})
        rpos[security] = rpos.get(security, 0) + settled_qty

        settled_cash = (settled_qty * cash) // qty if qty > 0 else 0
        state["cash"][receiver] = state["cash"].get(receiver, 0) - settled_cash
        state["cash"][deliverer] = state["cash"].get(deliverer, 0) + settled_cash

    reason = "" if outstanding_qty == 0 else "deliverer short"
    return {
        "settled_qty": settled_qty, "outstanding_qty": outstanding_qty,
        "reason": reason
    }
