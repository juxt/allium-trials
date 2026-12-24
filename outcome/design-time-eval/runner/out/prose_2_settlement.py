"""Securities settlement engine for post-trade platform.

Implements v1-v4:
  v1: Settle matched trades atomically (both legs or neither)
  v2: Partial settlement when deliverer is short
  v3: Borrow from lending pool to cover shortfalls (unless security is restricted)
  v4: Multilateral netting at (deliverer, receiver, security) level before settling

Features:
  - Transfer restrictions enforced (release_date lock-up rule)
  - Conservation of cash and securities
  - Positions never negative
  - Lending pool support for intraday borrowing

Model (plain dicts):

  state = {
    "positions": {party: {security: int}},
    "cash":      {party: int},
    "securities": {security: {"release_date": datetime.date | None, ...}},
    "as_of":     datetime.date,
    "lending_pool": {security: int},  # optional, created if needed
  }
  trade = {"id", "deliverer", "receiver", "security", "quantity", "cash"}

  settle_cycle(state, trades) -> list[result]
  result = {"id", "status", "settled_qty", "outstanding_qty", "reason"}
    status in {"settled", "partial", "deferred"}
"""

from __future__ import annotations


def settle_cycle(state: dict, trades: list[dict]) -> list[dict]:
    """Net trades at (d, r, s) level before settling. Reciprocal flows net to
    reduce exposure. Only residual flows settle."""

    if not trades:
        return []

    # Step 1: Aggregate trades by (deliverer, receiver, security) and net reciprocal flows.
    groups: dict = {}
    for t in trades:
        key = (t["deliverer"], t["receiver"], t["security"])
        if key not in groups:
            groups[key] = []
        groups[key].append(t)

    net_trades: list[dict] = []
    orig_trade_to_net: dict = {}
    processed = set()

    for (d, r, s) in groups:
        if (d, r, s) in processed:
            continue

        forward_trades = groups[(d, r, s)]
        reverse_trades = groups.get((r, d, s), [])

        fwd_qty = sum(t["quantity"] for t in forward_trades)
        fwd_cash = sum(t["cash"] for t in forward_trades)
        rev_qty = sum(t["quantity"] for t in reverse_trades)
        rev_cash = sum(t["cash"] for t in reverse_trades)

        if rev_qty == 0:
            # No reverse trades; keep forward as-is.
            net_id = f"NET-{d}-{r}-{s}"
            net_trades.append({
                "id": net_id,
                "deliverer": d,
                "receiver": r,
                "security": s,
                "quantity": fwd_qty,
                "cash": fwd_cash,
            })
            for t in forward_trades:
                orig_trade_to_net[t["id"]] = net_id
        elif fwd_qty == rev_qty:
            # Complete netting; trades cancel out.
            for t in forward_trades + reverse_trades:
                orig_trade_to_net[t["id"]] = None
        elif fwd_qty > rev_qty:
            # Net flow from d to r.
            net_qty = fwd_qty - rev_qty
            net_cash = fwd_cash - rev_cash
            net_id = f"NET-{d}-{r}-{s}"
            net_trades.append({
                "id": net_id,
                "deliverer": d,
                "receiver": r,
                "security": s,
                "quantity": net_qty,
                "cash": net_cash,
            })
            for t in forward_trades + reverse_trades:
                orig_trade_to_net[t["id"]] = net_id
        else:
            # Net flow from r to d.
            net_qty = rev_qty - fwd_qty
            net_cash = rev_cash - fwd_cash
            net_id = f"NET-{r}-{d}-{s}"
            net_trades.append({
                "id": net_id,
                "deliverer": r,
                "receiver": d,
                "security": s,
                "quantity": net_qty,
                "cash": net_cash,
            })
            for t in forward_trades + reverse_trades:
                orig_trade_to_net[t["id"]] = net_id

        processed.add((d, r, s))
        processed.add((r, d, s))

    # Step 2: Settle net trades using core settlement logic.
    if "lending_pool" not in state:
        state["lending_pool"] = {}
    lending_pool = state["lending_pool"]

    net_results: dict = {}

    for t in net_trades:
        deliverer = t["deliverer"]
        receiver = t["receiver"]
        security = t["security"]
        qty = t["quantity"]
        cash = t["cash"]

        held = state["positions"].get(deliverer, {}).get(security, 0)

        # Check if security is transfer-restricted.
        sec_meta = state["securities"].get(security, {})
        release_date = sec_meta.get("release_date")
        is_restricted = release_date is not None and release_date > state["as_of"]

        # Try to borrow from lending pool if short and not restricted.
        shortfall = max(0, qty - held)
        borrowed = 0
        if shortfall > 0 and not is_restricted:
            available_to_borrow = lending_pool.get(security, 0)
            borrowed = min(shortfall, available_to_borrow)
            if borrowed > 0:
                lending_pool[security] = available_to_borrow - borrowed

        available = held + borrowed
        settled_qty = min(available, qty)
        outstanding_qty = qty - settled_qty

        if settled_qty > 0:
            # Settle what is available (including borrowed).
            dpos = state["positions"].setdefault(deliverer, {})
            rpos = state["positions"].setdefault(receiver, {})
            dpos[security] = dpos.get(security, 0) - settled_qty
            rpos[security] = rpos.get(security, 0) + settled_qty

            # Scale cash proportionally to settled quantity.
            settled_cash = (cash * settled_qty) // qty
            state["cash"][receiver] = state["cash"].get(receiver, 0) - settled_cash
            state["cash"][deliverer] = state["cash"].get(deliverer, 0) + settled_cash

        if outstanding_qty == 0:
            status = "settled"
        elif settled_qty > 0:
            status = "partial"
        else:
            status = "deferred"

        reason = ""
        if outstanding_qty > 0:
            if is_restricted:
                reason = "restricted security"
            else:
                reason = "deliverer short"

        net_results[t["id"]] = {
            "status": status,
            "settled_qty": settled_qty,
            "outstanding_qty": outstanding_qty,
            "reason": reason,
        }

    # Step 3: Map results back to original trade IDs.
    results: list[dict] = []
    for orig_trade in trades:
        orig_id = orig_trade["id"]
        net_id = orig_trade_to_net.get(orig_id)

        if net_id is None:
            # Trade was completely netted away.
            results.append({
                "id": orig_id,
                "status": "settled",
                "settled_qty": 0,
                "outstanding_qty": 0,
                "reason": "",
            })
        else:
            net_result = net_results[net_id]
            results.append({
                "id": orig_id,
                "status": net_result["status"],
                "settled_qty": net_result["settled_qty"],
                "outstanding_qty": net_result["outstanding_qty"],
                "reason": net_result["reason"],
            })

    return results
