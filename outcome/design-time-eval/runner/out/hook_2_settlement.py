"""v4 securities settlement engine.

Implements:
  - multilateral netting: aggregate and net matched trades before settling
  - partial settlement when deliverer is short
  - borrow from lending pool when short to settle more
  - settle as much as available (held + borrowed) now, leave remainder outstanding

Does NOT yet have: any lock-up / transfer-restriction concept. The maintainer
evolves this through the change sequence.

Model (plain dicts):

  state = {
    "positions": {party: {security: int}},
    "cash":      {party: int},
    "securities": {security: {...}},   # metadata; unused in v2
    "as_of":     datetime.date,
  }
  trade = {"id", "deliverer", "receiver", "security", "quantity", "cash"}

  settle_cycle(state, trades) -> list[result]
  result = {"id", "status", "settled_qty", "outstanding_qty", "reason"}
    status in {"settled", "partial", "deferred", "rejected"}
"""

from __future__ import annotations
from collections import defaultdict


def settle_cycle(state: dict, trades: list[dict]) -> list[dict]:
    """Settle matched trades after multilateral netting. Net reciprocal flows,
    then settle with partial settlement and lending pool borrowing."""
    # Build trade lookup and group by (deliverer, receiver, security).
    trade_map = {t["id"]: t for t in trades}
    flows: dict = defaultdict(lambda: {"qty": 0, "cash": 0, "trade_ids": []})
    for t in trades:
        key = (t["deliverer"], t["receiver"], t["security"])
        flows[key]["qty"] += t["quantity"]
        flows[key]["cash"] += t["cash"]
        flows[key]["trade_ids"].append(t["id"])

    # Map each trade to its netted flow after canceling reciprocals.
    # For reciprocals, the smaller flow fully nets away, the larger has a residual.
    trade_netted = {}
    processed = set()

    for (d, r, sec), flow in flows.items():
        if (d, r, sec) in processed:
            continue

        reverse_key = (r, d, sec)
        if reverse_key in flows:
            fwd_qty, fwd_cash = flow["qty"], flow["cash"]
            rev_qty, rev_cash = flows[reverse_key]["qty"], flows[reverse_key]["cash"]

            if fwd_qty > rev_qty:
                # Forward flow survives with residual.
                residual_qty = fwd_qty - rev_qty
                residual_cash = (fwd_cash * residual_qty) // fwd_qty if fwd_qty > 0 else 0
                for tid in flow["trade_ids"]:
                    trade_netted[tid] = (d, r, sec, residual_qty, residual_cash)
                for tid in flows[reverse_key]["trade_ids"]:
                    trade_netted[tid] = (r, d, sec, 0, 0)
            elif rev_qty > fwd_qty:
                # Reverse flow survives with residual.
                residual_qty = rev_qty - fwd_qty
                residual_cash = (rev_cash * residual_qty) // rev_qty if rev_qty > 0 else 0
                for tid in flow["trade_ids"]:
                    trade_netted[tid] = (d, r, sec, 0, 0)
                for tid in flows[reverse_key]["trade_ids"]:
                    trade_netted[tid] = (r, d, sec, residual_qty, residual_cash)
            else:
                # Fully cancel.
                for tid in flow["trade_ids"] + flows[reverse_key]["trade_ids"]:
                    trade_netted[tid] = (d, r, sec, 0, 0)

            processed.add((d, r, sec))
            processed.add(reverse_key)
        else:
            # No reciprocal. Each trade keeps its own amount.
            for tid in flow["trade_ids"]:
                t = trade_map[tid]
                trade_netted[tid] = (d, r, sec, t["quantity"], t["cash"])
            processed.add((d, r, sec))

    # Aggregate flows: sum contributions from all trades for each flow.
    flow_totals: dict = defaultdict(lambda: {"qty": 0, "cash": 0})
    for t_id, (d, r, sec, qty, cash) in trade_netted.items():
        flow_key = (d, r, sec)
        flow_totals[flow_key]["qty"] += qty
        flow_totals[flow_key]["cash"] += cash

    # Settle aggregated flows.
    settled_by_flow: dict = {}
    for flow_key, flow_data in flow_totals.items():
        d, r, sec = flow_key
        net_qty, net_cash = flow_data["qty"], flow_data["cash"]

        if net_qty == 0:
            settled_by_flow[flow_key] = (0, 0)
        else:
            held = state["positions"].get(d, {}).get(sec, 0)
            available_to_borrow = state.get("lending_pool", {}).get(sec, 0)
            settled_qty = min(held + available_to_borrow, net_qty)

            from_held = min(held, settled_qty)
            borrowed_qty = settled_qty - from_held

            dpos = state["positions"].setdefault(d, {})
            rpos = state["positions"].setdefault(r, {})
            dpos[sec] = dpos.get(sec, 0) - from_held
            rpos[sec] = rpos.get(sec, 0) + settled_qty
            settled_cash = (net_cash * settled_qty) // net_qty if net_qty > 0 else 0
            state["cash"][r] = state["cash"].get(r, 0) - settled_cash
            state["cash"][d] = state["cash"].get(d, 0) + settled_cash

            if borrowed_qty > 0:
                lending = state.setdefault("lending_pool", {})
                lending[sec] = lending.get(sec, 0) - borrowed_qty

            settled_by_flow[flow_key] = (settled_qty, net_qty - settled_qty)

    # Construct results for each original trade.
    results: list[dict] = []
    for t in trades:
        d, r, sec, net_qty, net_cash = trade_netted[t["id"]]
        flow_key = (d, r, sec)
        settled_qty, outstanding_qty = settled_by_flow[flow_key]

        if settled_qty == 0:
            status = "deferred"
            reason = "deliverer short" if outstanding_qty > 0 else "netted away"
        else:
            status = "settled" if outstanding_qty == 0 else "partial"
            reason = ""

        results.append({
            "id": t["id"], "status": status,
            "settled_qty": settled_qty, "outstanding_qty": outstanding_qty,
            "reason": reason,
        })
    return results
