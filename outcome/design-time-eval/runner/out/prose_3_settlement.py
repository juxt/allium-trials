"""Securities settlement engine.

Implements:
  - v2: Partial settlement when deliverer is short
  - v3: Borrowing from intraday lending pool to cover shortfall
  - v4: Multilateral netting of matched trades across the cycle
  - (pending: lock-up / transfer-restriction enforcement)

Model (plain dicts):

  state = {
    "positions": {party: {security: int}},
    "cash":      {party: int},
    "securities": {security: {...}},   # metadata
    "as_of":     datetime.date,
    "lending_pool": {security: int},   # optional, borrowable units per security
  }
  trade = {"id", "deliverer", "receiver", "security", "quantity", "cash"}

  settle_cycle(state, trades) -> list[result]
  result = {"id", "status", "settled_qty", "outstanding_qty", "reason"}
    status in {"settled", "partial", "rejected"}
"""

from __future__ import annotations
from collections import defaultdict


def settle_cycle(state: dict, trades: list[dict]) -> list[dict]:
    """Settle trades with multilateral netting, partial settlement, and borrowing.

    Netting: Aggregate trades by (deliverer, receiver, security), then net
    reciprocal directions (A→B and B→A offset each other). Borrow from
    lending pool if needed. Settle what's available and leave the rest
    outstanding. Results map back to original trade IDs.
    """
    if not trades:
        return []

    # Stage 1: Group original trades by (deliverer, receiver, security).
    trade_groups = defaultdict(list)
    for t in trades:
        key = (t["deliverer"], t["receiver"], t["security"])
        trade_groups[key].append(t)

    # Stage 2: Create netted trades, accounting for reciprocal directions.
    netted_trades = []  # [{key, deliverer, receiver, security, qty, cash}, ...]
    processed_keys = set()

    for key, group in trade_groups.items():
        if key in processed_keys:
            continue

        deliverer, receiver, security = key
        fwd_qty = sum(t["quantity"] for t in group)
        fwd_cash = sum(t["cash"] for t in group)

        reverse_key = (receiver, deliverer, security)
        if reverse_key in trade_groups and reverse_key not in processed_keys:
            # Both directions exist; net them.
            rev_group = trade_groups[reverse_key]
            rev_qty = sum(t["quantity"] for t in rev_group)
            rev_cash = sum(t["cash"] for t in rev_group)

            if fwd_qty > rev_qty:
                # Forward direction dominates.
                net_qty = fwd_qty - rev_qty
                net_cash = (net_qty * fwd_cash) // fwd_qty if fwd_qty else 0
                netted_trades.append({
                    "key": key,
                    "deliverer": deliverer,
                    "receiver": receiver,
                    "security": security,
                    "qty": net_qty,
                    "cash": net_cash,
                })
            elif rev_qty > fwd_qty:
                # Reverse direction dominates.
                net_qty = rev_qty - fwd_qty
                net_cash = (net_qty * rev_cash) // rev_qty if rev_qty else 0
                netted_trades.append({
                    "key": reverse_key,
                    "deliverer": receiver,
                    "receiver": deliverer,
                    "security": security,
                    "qty": net_qty,
                    "cash": net_cash,
                })
            # else: equal, both cancel out; no netted trade.

            processed_keys.add(key)
            processed_keys.add(reverse_key)
        else:
            # No reciprocal; add forward as-is.
            netted_trades.append({
                "key": key,
                "deliverer": deliverer,
                "receiver": receiver,
                "security": security,
                "qty": fwd_qty,
                "cash": fwd_cash,
            })
            processed_keys.add(key)

    # Stage 3: Settle each netted trade (v3 logic: borrow, then settle).
    netted_settled = {}  # key -> settled_qty

    for nt in netted_trades:
        key = nt["key"]
        deliverer = nt["deliverer"]
        receiver = nt["receiver"]
        security = nt["security"]
        qty = nt["qty"]
        cash = nt["cash"]

        held = state["positions"].get(deliverer, {}).get(security, 0)

        # Try to borrow from lending pool to cover shortfall.
        if held < qty:
            shortfall = qty - held
            lending_pool = state.get("lending_pool", {})
            available_to_borrow = lending_pool.get(security, 0)
            borrow_amount = min(shortfall, available_to_borrow)

            if borrow_amount > 0:
                lending_pool[security] -= borrow_amount
                dpos = state["positions"].setdefault(deliverer, {})
                dpos[security] = dpos.get(security, 0) + borrow_amount
                held += borrow_amount

        # Settle what we can.
        settled_qty = min(held, qty)
        netted_settled[key] = settled_qty

        if settled_qty > 0:
            dpos = state["positions"].setdefault(deliverer, {})
            rpos = state["positions"].setdefault(receiver, {})
            dpos[security] = dpos.get(security, 0) - settled_qty
            rpos[security] = rpos.get(security, 0) + settled_qty

            settled_cash = (settled_qty * cash) // qty if qty else 0
            state["cash"][receiver] = state["cash"].get(receiver, 0) - settled_cash
            state["cash"][deliverer] = state["cash"].get(deliverer, 0) + settled_cash

    # Stage 4: Map netted results back to original trades.
    results = []
    for t in trades:
        key = (t["deliverer"], t["receiver"], t["security"])
        group = trade_groups[key]
        group_qty = sum(tr["quantity"] for tr in group)
        group_settled = netted_settled.get(key, 0)

        # Allocate settlement proportionally among trades in the group.
        t_settled = (t["quantity"] * group_settled) // group_qty if group_qty else 0
        t_outstanding = t["quantity"] - t_settled

        if t_settled == 0 and t["quantity"] > 0:
            status = "rejected"
            reason = "deliverer short"
        elif t_outstanding > 0:
            status = "partial"
            reason = "deliverer short"
        else:
            status = "settled"
            reason = ""

        results.append({
            "id": t["id"],
            "status": status,
            "settled_qty": t_settled,
            "outstanding_qty": t_outstanding,
            "reason": reason,
        })

    return results
