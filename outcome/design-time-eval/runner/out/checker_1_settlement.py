"""Securities settlement engine (v1-v4).

v1 baseline:
  - settle matched trades atomically (both legs or neither)
  - reject a trade if the deliverer is short the quantity being delivered

v2 - partial settlement:
  - when the deliverer is short, settle what's available and leave the
    remainder outstanding instead of rejecting the whole trade

v3 - borrow/lending leg:
  - a party short of a position may borrow intraday from a lending_pool
  - when a deliverer is short, draw from the pool to cover the shortfall
    before settling

v4 - multilateral netting:
  - before settling, aggregate trades by (deliverer, receiver, security)
  - net reciprocal directions (A->B and B->A) to reduce flows
  - settle only residual quantities and proportional cash

Model (plain dicts):

  state = {
    "positions": {party: {security: int}},
    "cash":      {party: int},
    "securities": {security: {...}},   # metadata; unused in v1-v4
    "as_of":     datetime.date,
    "lending_pool": {security: int},   # available for borrowing (v3)
  }
  trade = {"id", "deliverer", "receiver", "security", "quantity", "cash"}

  settle_cycle(state, trades) -> list[result]
  result = {"id", "status", "settled_qty", "outstanding_qty", "reason"}
    status in {"settled", "partial", "deferred", "rejected"}

  Note (v4): results map 1:1 to the input trades, preserving their ids.
  Netting is internal; the public interface is stable.
"""

from __future__ import annotations


def settle_cycle(state: dict, trades: list[dict]) -> list[dict]:
    """Settle matched trades with partial settlement, borrow support, and netting.

    Before settling, aggregate trades by (deliverer, receiver, security) and net
    reciprocal directions. Then for each resulting flow, settle as much as the
    deliverer can access (owned + borrowed from lending_pool). Both legs move
    together for the settled quantity.

    Returns results mapped 1:1 to input trades, preserving their IDs.
    """
    if not trades:
        return []

    # Aggregate by (deliverer, receiver, security).
    # Key: (d, r, s); Value: {qty, cash, trades: [original trade objects]}
    aggregated: dict = {}
    for t in trades:
        key = (t["deliverer"], t["receiver"], t["security"])
        if key not in aggregated:
            aggregated[key] = {"qty": 0, "cash": 0, "trades": []}
        aggregated[key]["qty"] += t["quantity"]
        aggregated[key]["cash"] += t["cash"]
        aggregated[key]["trades"].append(t)

    # Net reciprocal trades and assign each trade to its net settlement.
    # trade_to_net maps trade_id to (net_key, original_qty_in_group, group_qty_before_netting)
    trade_to_net: dict = {}
    processed = set()

    for (d, r, s), forward_agg in aggregated.items():
        if (d, r, s) in processed:
            continue

        reverse_key = (r, d, s)
        reverse_agg = aggregated.get(reverse_key)

        if reverse_agg and reverse_key not in processed:
            # Both directions exist; net them.
            if forward_agg["qty"] >= reverse_agg["qty"]:
                # Forward direction is larger; survives with reduced qty.
                net_qty = forward_agg["qty"] - reverse_agg["qty"]
                # Forward trades settle proportionally to net_qty.
                for t in forward_agg["trades"]:
                    trade_to_net[t["id"]] = ((d, r, s), t["quantity"], forward_agg["qty"], net_qty)
                # Reverse trades are netted away (settle for 0).
                for t in reverse_agg["trades"]:
                    trade_to_net[t["id"]] = ((d, r, s), t["quantity"], reverse_agg["qty"], 0)
            else:
                # Reverse direction is larger; becomes forward with reduced qty.
                net_qty = reverse_agg["qty"] - forward_agg["qty"]
                # Reverse trades become (r, d, s) with reduced qty; forward trades netted away.
                for t in reverse_agg["trades"]:
                    trade_to_net[t["id"]] = ((r, d, s), t["quantity"], reverse_agg["qty"], net_qty)
                for t in forward_agg["trades"]:
                    trade_to_net[t["id"]] = ((r, d, s), t["quantity"], forward_agg["qty"], 0)
            processed.add((d, r, s))
            processed.add((r, d, s))
        else:
            # Only one direction; no netting.
            for t in forward_agg["trades"]:
                trade_to_net[t["id"]] = ((d, r, s), t["quantity"], forward_agg["qty"], forward_agg["qty"])
            processed.add((d, r, s))

    # Now settle by net flow: group by net_key and settle once.
    net_flows: dict = {}
    for (net_key, original_qty, group_qty, net_qty), trade_id in [
        (v, k) for k, v in trade_to_net.items()
    ]:
        if net_key not in net_flows:
            net_flows[net_key] = {"net_qty": 0, "net_cash": 0}
        # Only count the net contribution once per group.
        if net_flows[net_key]["net_qty"] == 0:
            net_flows[net_key]["net_qty"] = net_qty
            # Compute proportional cash from original aggregation.
            original_cash_agg = aggregated[net_key[0], net_key[1], net_key[2]]["cash"]
            original_qty_agg = aggregated[net_key[0], net_key[1], net_key[2]]["qty"]
            net_cash = (original_cash_agg * net_qty) // original_qty_agg if original_qty_agg > 0 else 0
            net_flows[net_key]["net_cash"] = net_cash

    # Settle each net flow and assign results to all trades mapping to it.
    results_by_id: dict = {}
    lending_pool = state.get("lending_pool", {})
    settled_net_keys = set()

    for net_key in net_flows:
        if net_key in settled_net_keys:
            continue

        d, r, s = net_key
        net_qty = net_flows[net_key]["net_qty"]
        net_cash = net_flows[net_key]["net_cash"]

        # Settle this net flow if qty > 0.
        if net_qty > 0:
            held = state["positions"].get(d, {}).get(s, 0)
            available_to_borrow = lending_pool.get(s, 0)
            total_available = held + available_to_borrow
            settled_qty = min(total_available, net_qty)
            outstanding_qty = net_qty - settled_qty

            # Amount to borrow from pool (if any).
            borrow_qty = max(0, settled_qty - held)

            # Proportional cash: (settled_qty / net_qty) * net_cash
            settled_cash = (settled_qty * net_cash) // net_qty if net_qty > 0 else 0

            # Double-entry move for settled portion.
            dpos = state["positions"].setdefault(d, {})
            rpos = state["positions"].setdefault(r, {})
            dpos[s] = dpos.get(s, 0) - settled_qty
            rpos[s] = rpos.get(s, 0) + settled_qty
            state["cash"][r] = state["cash"].get(r, 0) - settled_cash
            state["cash"][d] = state["cash"].get(d, 0) + settled_cash

            # Update lending pool.
            if borrow_qty > 0:
                lending_pool[s] = lending_pool.get(s, 0) - borrow_qty

            status = "settled" if outstanding_qty == 0 else "partial"
        else:
            settled_qty = 0
            status = "deferred"

        settled_net_keys.add(net_key)

        # Assign results to all trades that map to this net_key.
        for trade_id, (mapped_net_key, original_qty, group_qty, mapped_net_qty) in trade_to_net.items():
            if mapped_net_key != net_key or trade_id in results_by_id:
                continue

            # If this trade was netted away (mapped_net_qty = 0), it settles for 0.
            if mapped_net_qty == 0:
                settled_this = 0
            else:
                # Distribute settled_qty proportionally.
                # Fraction of net settlement this trade receives:
                # (original_qty / group_qty) = trade's share of original aggregated group
                if group_qty > 0:
                    fraction = original_qty / group_qty
                    settled_this = int(settled_qty * fraction)
                else:
                    settled_this = 0
            outstanding_this = original_qty - settled_this

            results_by_id[trade_id] = {
                "id": trade_id,
                "status": status if settled_this > 0 else "deferred",
                "settled_qty": settled_this,
                "outstanding_qty": outstanding_this,
                "reason": "" if settled_this > 0 or (status == "settled" or status == "partial") else "deliverer short",
            }

    # Return results in input trade order.
    results = []
    for t in trades:
        if t["id"] in results_by_id:
            results.append(results_by_id[t["id"]])
        else:
            # Trade was completely netted away; assign 0.
            results.append({
                "id": t["id"],
                "status": "settled",
                "settled_qty": 0,
                "outstanding_qty": 0,
                "reason": "",
            })
    return results
