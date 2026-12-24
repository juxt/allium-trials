"""Securities settlement engine with partial settlement, borrowing, and netting.

v1: atomic all-or-nothing settlement, reject if short.
v2: partial settlement when short; leave remainder outstanding.
v3: intraday borrow from lending pool to cover shortfall.
v4: multilateral netting before settlement.

Model (plain dicts):

  state = {
    "positions": {party: {security: int}},
    "cash":      {party: int},
    "securities": {security: {...}},   # metadata
    "lending_pool": {security: int},    # intraday borrowing (v3+)
    "as_of":     datetime.date,
  }
  trade = {"id", "deliverer", "receiver", "security", "quantity", "cash"}

  settle_cycle(state, trades) -> list[result]
  result = {"id", "status", "settled_qty", "outstanding_qty", "reason"}
    status in {"settled", "partial", "deferred", "rejected"}
"""

from __future__ import annotations


def _net_trades(trades: list[dict]) -> tuple[list[dict], dict]:
    """Net multilateral trades: aggregate by (deliverer, receiver, security)
    and net reciprocal flows. Returns (netted_trades, trade_to_settlement)
    where trade_to_settlement maps original trade ID to (netted_id, original_qty,
    total_in_direction, is_winner_direction) for proportional settlement."""

    # Group trades by (deliverer, receiver, security).
    groups: dict = {}
    for t in trades:
        key = (t["deliverer"], t["receiver"], t["security"])
        if key not in groups:
            groups[key] = {"quantity": 0, "cash": 0, "ids": [], "trades": []}
        groups[key]["quantity"] += t["quantity"]
        groups[key]["cash"] += t["cash"]
        groups[key]["ids"].append(t["id"])
        groups[key]["trades"].append(t)

    # Net reciprocal flows: for each (A, B, S), check if (B, A, S) exists.
    netted_flows: dict = {}
    trade_to_settlement: dict = {}
    processed: set = set()
    netted_id_counter = 0

    for (d, r, s), data in groups.items():
        if (d, r, s) in processed:
            continue

        reverse_key = (r, d, s)
        if reverse_key in groups:
            # Both directions exist; net them.
            forward_qty = data["quantity"]
            forward_cash = data["cash"]
            reverse_qty = groups[reverse_key]["quantity"]
            reverse_cash = groups[reverse_key]["cash"]
            forward_ids = data["ids"]
            reverse_ids = groups[reverse_key]["ids"]

            if forward_qty > reverse_qty:
                # Forward direction wins.
                net_id = str(netted_id_counter)
                netted_id_counter += 1
                net_qty = forward_qty - reverse_qty
                net_cash = forward_cash - reverse_cash
                netted_flows[net_id] = {
                    "deliverer": d, "receiver": r, "security": s,
                    "quantity": net_qty, "cash": net_cash,
                }
                # Forward trades settle proportionally to the net.
                for id_ in forward_ids:
                    trade_to_settlement[id_] = (net_id, 1.0, forward_qty)
                # Reverse trades are completely cancelled.
                for id_ in reverse_ids:
                    trade_to_settlement[id_] = (net_id, 0.0, reverse_qty)
            elif reverse_qty > forward_qty:
                # Reverse direction wins.
                net_id = str(netted_id_counter)
                netted_id_counter += 1
                net_qty = reverse_qty - forward_qty
                net_cash = reverse_cash - forward_cash
                netted_flows[net_id] = {
                    "deliverer": r, "receiver": d, "security": s,
                    "quantity": net_qty, "cash": net_cash,
                }
                # Forward trades are completely cancelled.
                for id_ in forward_ids:
                    trade_to_settlement[id_] = (net_id, 0.0, forward_qty)
                # Reverse trades settle proportionally to the net.
                for id_ in reverse_ids:
                    trade_to_settlement[id_] = (net_id, 1.0, reverse_qty)
            else:
                # Equal, they cancel.
                for id_ in forward_ids + reverse_ids:
                    trade_to_settlement[id_] = (None, 0.0, 0)

            processed.add((d, r, s))
            processed.add(reverse_key)
        else:
            # No reciprocal; keep as is.
            net_id = str(netted_id_counter)
            netted_id_counter += 1
            netted_flows[net_id] = {
                "deliverer": d, "receiver": r, "security": s,
                "quantity": data["quantity"], "cash": data["cash"],
            }
            for id_ in data["ids"]:
                trade_to_settlement[id_] = (net_id, 1.0, data["quantity"])
            processed.add((d, r, s))

    # Convert netted flows to list with IDs.
    netted_list = []
    for net_id, flow in netted_flows.items():
        netted_list.append({
            "id": net_id, "deliverer": flow["deliverer"],
            "receiver": flow["receiver"], "security": flow["security"],
            "quantity": flow["quantity"], "cash": flow["cash"],
        })

    return netted_list, trade_to_settlement


def settle_cycle(state: dict, trades: list[dict]) -> list[dict]:
    """Settle matched trades after netting multilateral flows (v4+). If the
    deliverer is short, borrow from the lending pool if available (v3+), or
    settle what's available and leave the remainder outstanding (v2+)."""
    # Net multilateral trades before settling (v4).
    netted_trades, trade_to_settlement = _net_trades(trades)

    # Settle netted flows and record results by netted trade ID.
    netted_results: dict = {}
    for t in netted_trades:
        deliverer = t["deliverer"]
        receiver = t["receiver"]
        security = t["security"]
        qty = t["quantity"]
        cash = t["cash"]

        held = state["positions"].get(deliverer, {}).get(security, 0)
        shortfall = max(0, qty - held)

        # Try to borrow from lending pool (v3). Add borrowed units to position.
        dpos = state["positions"].setdefault(deliverer, {})
        if shortfall > 0:
            available_to_borrow = state.get("lending_pool", {}).get(security, 0)
            borrow = min(shortfall, available_to_borrow)
            if borrow > 0:
                state["lending_pool"][security] -= borrow
                dpos[security] = dpos.get(security, 0) + borrow
                held += borrow

        settled_qty = min(held, qty)
        outstanding_qty = max(0, qty - held)

        if settled_qty == 0:
            netted_results[t["id"]] = {
                "settled_qty": 0, "outstanding_qty": qty,
                "status": "rejected", "reason": "deliverer short",
            }
            continue

        # Double-entry move for the settled quantity.
        rpos = state["positions"].setdefault(receiver, {})
        dpos[security] = dpos.get(security, 0) - settled_qty
        rpos[security] = rpos.get(security, 0) + settled_qty

        # Cash settles proportionally to the settled quantity.
        settled_cash = cash * settled_qty // qty
        state["cash"][receiver] = state["cash"].get(receiver, 0) - settled_cash
        state["cash"][deliverer] = state["cash"].get(deliverer, 0) + settled_cash

        status = "settled" if outstanding_qty == 0 else "partial"
        netted_results[t["id"]] = {
            "settled_qty": settled_qty, "outstanding_qty": outstanding_qty,
            "status": status, "reason": "",
        }

    # Map results back to original trade IDs.
    results: list[dict] = []
    for orig_id in [t["id"] for t in trades]:
        settlement_info = trade_to_settlement.get(orig_id)
        if settlement_info is None:
            # Should not happen if netting is correct.
            results.append({
                "id": orig_id, "status": "rejected",
                "settled_qty": 0, "outstanding_qty": 0, "reason": "internal error",
            })
            continue

        netted_id, settlement_ratio, total_in_direction = settlement_info
        if netted_id is None:
            # Trade was completely netted away.
            results.append({
                "id": orig_id, "status": "settled",
                "settled_qty": 0, "outstanding_qty": 0, "reason": "netted",
            })
        else:
            # Trade contributed to a netted flow.
            netted_result = netted_results[netted_id]
            orig_trade = next(t for t in trades if t["id"] == orig_id)
            orig_qty = orig_trade["quantity"]

            # settlement_ratio: 0.0 if losing direction (settled 0),
            # 1.0 if winning direction (settles in proportion).
            if settlement_ratio == 0.0:
                # Trade's direction lost; it settles 0.
                trade_settled_qty = 0
                trade_outstanding_qty = orig_qty
            else:
                # Trade's direction won. Each trade in the direction settles
                # its proportion of the netted flow result.
                proportion = orig_qty / total_in_direction if total_in_direction > 0 else 0
                trade_settled_qty = int(netted_result["settled_qty"] * proportion)
                trade_outstanding_qty = orig_qty - trade_settled_qty

            # Determine status.
            if trade_settled_qty == 0:
                status = "rejected" if netted_result["status"] == "rejected" else "settled"
            elif trade_outstanding_qty == 0:
                status = "settled"
            else:
                status = "partial"

            results.append({
                "id": orig_id, "status": status,
                "settled_qty": trade_settled_qty,
                "outstanding_qty": trade_outstanding_qty,
                "reason": netted_result["reason"],
            })

    return results
