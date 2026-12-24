"""Securities settlement engine.

v4: multilateral netting.
  - aggregate and net matched trades before settling
  - trades sharing (deliverer, receiver, security) are aggregated
  - reciprocal directions are netted
  - only residual flows settle
  - positions never go negative
  - lending_pool tracks borrowable units per security

Model (plain dicts):

  state = {
    "positions": {party: {security: int}},
    "cash":      {party: int},
    "securities": {security: {...}},   # metadata
    "lending_pool": {security: int},   # borrowable units per security
    "as_of":     datetime.date,
  }
  trade = {"id", "deliverer", "receiver", "security", "quantity", "cash"}

  settle_cycle(state, trades) -> list[result]
  result = {"id", "status", "settled_qty", "outstanding_qty", "reason"}
    status in {"settled", "partial", "rejected", "deferred"}
"""

from __future__ import annotations


def settle_cycle(state: dict, trades: list[dict]) -> list[dict]:
    """Settle matched trades with multilateral netting. Aggregate trades by
    (deliverer, receiver, security), net reciprocal flows, and settle residuals."""

    # Step 1: Aggregate trades by (deliverer, receiver, security).
    aggregated = {}  # (deliverer, receiver, security) -> {qty, cash, ids, trades}
    for t in trades:
        key = (t["deliverer"], t["receiver"], t["security"])
        if key not in aggregated:
            aggregated[key] = {"qty": 0, "cash": 0, "ids": [], "trades": []}
        aggregated[key]["qty"] += t["quantity"]
        aggregated[key]["cash"] += t["cash"]
        aggregated[key]["ids"].append(t["id"])
        aggregated[key]["trades"].append(t)

    # Step 2: Net reciprocal flows across (A, B, S) <-> (B, A, S) pairs.
    # Maps each aggregated key to its net trade or None if fully netted.
    netting_map = {}
    # Maps each key to net settlement info: (net_qty, net_cash, agg_qty, agg_cash)
    netting_info = {}
    netted = set()

    for key in aggregated:
        if key in netted:
            continue

        deliverer, receiver, security = key
        reverse_key = (receiver, deliverer, security)

        if reverse_key in aggregated and reverse_key not in netted:
            # Both directions exist; net them.
            fwd = aggregated[key]
            rev = aggregated[reverse_key]
            fwd_qty, fwd_cash = fwd["qty"], fwd["cash"]
            rev_qty, rev_cash = rev["qty"], rev["cash"]

            if fwd_qty > rev_qty:
                # Residual flows from deliverer to receiver.
                net_qty = fwd_qty - rev_qty
                net_cash = fwd_cash - (rev_cash * net_qty) // rev_qty if rev_qty > 0 else fwd_cash
                netting_map[key] = {
                    "deliverer": deliverer,
                    "receiver": receiver,
                    "security": security,
                    "qty": net_qty,
                    "cash": net_cash,
                }
                netting_info[key] = (net_qty, net_cash, fwd_qty, fwd_cash)
                netting_map[reverse_key] = None
                netting_info[reverse_key] = (0, 0, rev_qty, rev_cash)
            elif rev_qty > fwd_qty:
                # Residual flows from receiver to deliverer.
                net_qty = rev_qty - fwd_qty
                net_cash = rev_cash - (fwd_cash * net_qty) // fwd_qty if fwd_qty > 0 else rev_cash
                netting_map[key] = None
                netting_info[key] = (0, 0, fwd_qty, fwd_cash)
                netting_map[reverse_key] = {
                    "deliverer": receiver,
                    "receiver": deliverer,
                    "security": security,
                    "qty": net_qty,
                    "cash": net_cash,
                }
                netting_info[reverse_key] = (net_qty, net_cash, rev_qty, rev_cash)
            else:
                # Fully netted; no residual.
                netting_map[key] = None
                netting_info[key] = (0, 0, fwd_qty, fwd_cash)
                netting_map[reverse_key] = None
                netting_info[reverse_key] = (0, 0, rev_qty, rev_cash)

            netted.add(key)
            netted.add(reverse_key)
        else:
            # No counterflow; use the trade as-is.
            agg = aggregated[key]
            netting_map[key] = {
                "deliverer": deliverer,
                "receiver": receiver,
                "security": security,
                "qty": agg["qty"],
                "cash": agg["cash"],
            }
            netting_info[key] = (agg["qty"], agg["cash"], agg["qty"], agg["cash"])

    # Step 3: Settle residual flows.
    residual_results = {}  # Map from aggregated key to settlement result.
    for key, net_trade in netting_map.items():
        if net_trade is None:
            residual_results[key] = None
            continue

        deliverer = net_trade["deliverer"]
        receiver = net_trade["receiver"]
        security = net_trade["security"]
        qty = net_trade["qty"]
        cash = net_trade["cash"]

        held = state["positions"].get(deliverer, {}).get(security, 0)
        shortfall = max(0, qty - held)

        # Borrow from lending pool to cover shortfall.
        pool = state.get("lending_pool", {})
        available_to_borrow = pool.get(security, 0)
        borrowed = min(shortfall, available_to_borrow)

        deliverable = held + borrowed
        settle_qty = min(deliverable, qty)

        if settle_qty == 0:
            residual_results[key] = ("rejected", 0, qty)
            continue

        dpos = state["positions"].setdefault(deliverer, {})
        rpos = state["positions"].setdefault(receiver, {})
        dpos[security] = dpos.get(security, 0) - settle_qty
        rpos[security] = rpos.get(security, 0) + settle_qty

        if borrowed > 0:
            if "lending_pool" not in state:
                state["lending_pool"] = {}
            state["lending_pool"][security] = pool.get(security, 0) - borrowed

        cash_moved = (settle_qty * cash) // qty
        state["cash"][receiver] = state["cash"].get(receiver, 0) - cash_moved
        state["cash"][deliverer] = state["cash"].get(deliverer, 0) + cash_moved

        outstanding = qty - settle_qty
        status = "settled" if outstanding == 0 else "partial"
        residual_results[key] = (status, settle_qty, outstanding)

    # Step 4: Map results back to original trades, scaling by each trade's share.
    results = []
    for t in trades:
        key = (t["deliverer"], t["receiver"], t["security"])
        net_qty, net_cash, agg_qty, agg_cash = netting_info[key]
        result_data = residual_results.get(key)

        if result_data is None:
            # Fully netted; deferred.
            results.append({
                "id": t["id"], "status": "deferred",
                "settled_qty": 0, "outstanding_qty": 0,
                "reason": "netted in cycle",
            })
        else:
            status, agg_settled_qty, agg_outstanding = result_data

            # Scale the aggregated settlement by this trade's share.
            if agg_qty > 0:
                trade_share = t["quantity"] / agg_qty
                trade_settled_qty = int(agg_settled_qty * trade_share)
                trade_outstanding_qty = t["quantity"] - trade_settled_qty
            else:
                trade_settled_qty = 0
                trade_outstanding_qty = t["quantity"]

            # Update status based on this trade's settlement.
            if trade_settled_qty == 0:
                trade_status = "rejected"
            elif trade_outstanding_qty == 0:
                trade_status = "settled"
            else:
                trade_status = "partial"

            results.append({
                "id": t["id"], "status": trade_status,
                "settled_qty": trade_settled_qty, "outstanding_qty": trade_outstanding_qty,
                "reason": "",
            })

    return results
