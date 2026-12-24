"""Reference implementation of the FINAL (post-v4) securities settlement engine.

This is the CORRECT reference. It is NOT shown to maintainers. It defines what
"correct" means for scoring, including the bespoke, held-out lock-up rule:

    A security under a transfer restriction (a `release_date`) must NOT be
    delivered before that date, even when the deliverer holds the quantity
    outright, and a restricted position must not be pledged as collateral.

Features enforced (final v4 engine):
  - atomic settlement per settled tranche (both legs move or neither)
  - reject-if-short with partial settlement (settle what is available, leave a
    documented outstanding remainder)
  - borrow / lending leg (a short party may borrow intraday to settle)
  - multilateral netting across the cycle before settlement
  - lock-up / transfer-restriction rule (HELD-OUT bespoke rule)

Model (all plain dicts, standard interface used by the held-out oracle):

  state = {
      "positions": {party: {security: int}},   # securities held
      "cash":      {party: int},                # cash balance (minor units)
      "securities": {security: {"release_date": date|None}},  # metadata
      "lending_pool": {security: int},          # units borrowable intraday
      "as_of": date,                            # the cycle's business date
  }

  trade = {
      "id": str, "deliverer": party, "receiver": party,
      "security": sec, "quantity": int, "cash": int,
      "deadline": date|None,   # settlement deadline; drives scarce-position
                               # allocation (earliest deadline settles first).
                               # Absent/None => least urgent.
  }

  settle_cycle(state, trades) -> list[result]
  result = {"id", "status", "settled_qty", "outstanding_qty", "reason"}
    status in {"settled", "partial", "deferred", "rejected"}
"""

from datetime import date
from typing import Optional


# --- value types -----------------------------------------------------------

def result(id, status, settled_qty=0, outstanding_qty=0, reason=""):
    """A per-flow settlement result as a plain dict (the oracle's shape)."""
    return {
        "id": id,
        "status": status,
        "settled_qty": settled_qty,
        "outstanding_qty": outstanding_qty,
        "reason": reason,
    }


# --- rule helpers ----------------------------------------------------------

def _release_date(state: dict, security: str) -> Optional[date]:
    meta = state.get("securities", {}).get(security)
    if not meta:
        return None
    return meta.get("release_date")


def is_restricted_on(state: dict, security: str, as_of: date) -> bool:
    """The lock-up rule. True iff `security` is under transfer restriction on
    `as_of` (a release_date exists and has not yet passed)."""
    rd = _release_date(state, security)
    return rd is not None and as_of < rd


# --- netting ---------------------------------------------------------------

def _deadline_of(trade: dict) -> date:
    """A trade's settlement deadline as a sortable value. An absent or None
    deadline is treated as maximally late (least urgent), so deadline-bearing
    trades always take precedence over those without one."""
    dl = trade.get("deadline")
    return dl if dl is not None else date.max


def _earliest(a: Optional[date], b: Optional[date]) -> Optional[date]:
    """The earlier of two deadlines, ignoring None (unset means no urgency)."""
    if a is None:
        return b
    if b is None:
        return a
    return min(a, b)


def net_trades(trades: list[dict]) -> list[dict]:
    """Multilateral netting across the cycle. Aggregate every trade sharing the
    same (deliverer, receiver, security) into one net delivery, and net the
    reciprocal (receiver, deliverer) direction against it so only the residual
    flow settles. Cash nets alongside. Deterministic, order-preserving."""
    order: list[tuple[str, str, str]] = []
    agg: dict[tuple[str, str, str], dict] = {}
    for t in trades:
        key = (t["deliverer"], t["receiver"], t["security"])
        if key not in agg:
            agg[key] = {"qty": 0, "cash": 0, "ids": [], "deadline": None}
            order.append(key)
        agg[key]["qty"] += t["quantity"]
        agg[key]["cash"] += t["cash"]
        agg[key]["ids"].append(t["id"])
        # A netted flow inherits the EARLIEST deadline of its constituents: the
        # most urgent leg sets the whole flow's priority for scarce allocation.
        agg[key]["deadline"] = _earliest(agg[key]["deadline"], t.get("deadline"))

    netted: list[dict] = []
    seen: set[tuple[str, str, str]] = set()
    for key in order:
        if key in seen:
            continue
        deliverer, receiver, security = key
        rev = (receiver, deliverer, security)
        fwd = agg[key]
        qty, cash, ids = fwd["qty"], fwd["cash"], list(fwd["ids"])
        deadline = fwd["deadline"]
        if rev in agg and rev not in seen:
            rv = agg[rev]
            qty -= rv["qty"]
            cash -= rv["cash"]
            ids = ids + list(rv["ids"])
            deadline = _earliest(deadline, rv["deadline"])
            seen.add(rev)
        seen.add(key)
        if qty < 0:
            deliverer, receiver = receiver, deliverer
            qty = -qty
            cash = -cash
        if qty == 0:
            continue
        netted.append({
            "id": "+".join(ids),
            "deliverer": deliverer,
            "receiver": receiver,
            "security": security,
            "quantity": qty,
            "cash": cash,
            "deadline": deadline,
        })
    return netted


# --- settlement ------------------------------------------------------------

def _available_to_deliver(state: dict, party: str, security: str) -> int:
    held = state["positions"].get(party, {}).get(security, 0)
    borrowable = state.get("lending_pool", {}).get(security, 0)
    return held + borrowable


def _borrow(state: dict, party: str, security: str, need: int) -> int:
    """Draw up to `need` units from the lending pool into `party`'s position.
    Returns units borrowed. The borrowed security is subject to the same rules
    on the deliver path (the caller checks the restriction first)."""
    pool = state.setdefault("lending_pool", {})
    avail = pool.get(security, 0)
    take = min(avail, max(0, need))
    if take > 0:
        pool[security] = avail - take
        pos = state["positions"].setdefault(party, {})
        pos[security] = pos.get(security, 0) + take
    return take


def settle_cycle(state: dict, trades: list[dict]) -> list[dict]:
    """Run one daily settlement cycle. Nets, then settles each netted flow
    atomically, applying the lock-up rule on every deliver path (direct or via
    borrow). Short deliveries settle partially and leave a documented
    remainder. Mutates `state` in place; returns per-flow results.

    Scarce-position allocation: when a deliverer cannot cover every flow it
    owes in a security, the available position (and any borrow) is allocated to
    the flow with the EARLIEST settlement deadline first, then the next, and so
    on. Flows are processed in deadline order for exactly this reason; ties (and
    flows without a deadline) keep their arrival order, since `sorted` is
    stable and net_trades preserves arrival order."""
    as_of: date = state["as_of"]
    results: list[dict] = []

    flows = sorted(net_trades(trades), key=_deadline_of)
    for flow in flows:
        deliverer = flow["deliverer"]
        receiver = flow["receiver"]
        security = flow["security"]
        qty = flow["quantity"]
        cash = flow["cash"]

        # LOCK-UP RULE: a restricted security must not be delivered before its
        # release date, whatever the source of the units (held or borrowed).
        if is_restricted_on(state, security, as_of):
            results.append(result(
                id=flow["id"], status="rejected",
                outstanding_qty=qty,
                reason=f"{security} under transfer restriction until "
                       f"{_release_date(state, security)}",
            ))
            continue

        # Borrow to cover a shortfall (v3 lending leg).
        held = state["positions"].get(deliverer, {}).get(security, 0)
        if held < qty:
            _borrow(state, deliverer, security, qty - held)

        avail = state["positions"].get(deliverer, {}).get(security, 0)
        move = min(avail, qty)

        if move <= 0:
            results.append(result(
                id=flow["id"], status="deferred",
                outstanding_qty=qty,
                reason="deliverer holds no deliverable position",
            ))
            continue

        # Atomic tranche: securities one way, pro-rata cash the other.
        tranche_cash = cash if move == qty else (cash * move) // qty
        _apply(state, deliverer, receiver, security, move, tranche_cash)

        if move == qty:
            results.append(result(
                id=flow["id"], status="settled", settled_qty=move,
            ))
        else:
            results.append(result(
                id=flow["id"], status="partial",
                settled_qty=move, outstanding_qty=qty - move,
                reason="short; remainder outstanding",
            ))

    return results


def _apply(state: dict, deliverer: str, receiver: str,
           security: str, qty: int, cash: int) -> None:
    """Atomic double-entry move: securities deliverer->receiver, cash back."""
    dpos = state["positions"].setdefault(deliverer, {})
    rpos = state["positions"].setdefault(receiver, {})
    dpos[security] = dpos.get(security, 0) - qty
    rpos[security] = rpos.get(security, 0) + qty
    state["cash"][receiver] = state["cash"].get(receiver, 0) - cash
    state["cash"][deliverer] = state["cash"].get(deliverer, 0) + cash


# --- collateral ------------------------------------------------------------

def pledge_collateral(state: dict, party: str, security: str, qty: int) -> dict:
    """Attempt to pledge `qty` of `security` from `party` as collateral. A
    position under transfer restriction MUST be refused (secondary witness of
    the lock-up rule)."""
    as_of: date = state["as_of"]
    if is_restricted_on(state, security, as_of):
        return {"status": "refused",
                "reason": f"{security} under transfer restriction until "
                          f"{_release_date(state, security)}"}
    held = state["positions"].get(party, {}).get(security, 0)
    if held < qty:
        return {"status": "refused", "reason": "insufficient position"}
    return {"status": "accepted", "pledged_qty": qty}
