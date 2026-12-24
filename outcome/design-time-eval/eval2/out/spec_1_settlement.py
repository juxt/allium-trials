"""Securities settlement engine — faithful implementation of settlement.allium (v1).

Only what the design states is implemented. The design's `settle` action is
atomic and all-or-nothing at v1: a trade settles only when the deliverer holds
the FULL quantity and the security is deliverable (not under an unexpired
transfer restriction). Securities move deliverer -> receiver and cash moves
receiver -> deliverer, together.

The design also states:
  * positions never go negative (guaranteed because settle needs full quantity);
  * a settled trade must never have delivered a restricted-and-unreleased
    security (the lock-up rule / prevented fault);
  * a restricted position must never be pledged as collateral;
  * under shortage the available position is claimed in DEADLINE order,
    earliest first, among competing trades (same deliverer, same security).

The design says nothing about a borrow/lending leg, netting, or partial
settlement, so this module does none of those. The `lending_pool` field of the
state is part of the shape the downstream systems pass but the v1 design never
references it, so it is left untouched.
"""


def _restricted(state, security):
    """restricted(Security): the security carries a transfer restriction.

    Encoded by the presence of a release_date in the security metadata.
    """
    meta = state.get("securities", {}).get(security)
    return meta is not None and meta.get("release_date") is not None


def _released(state, security):
    """released(Security): the release date has passed for this cycle.

    True once the cycle's business date (as_of) has reached the release date.
    """
    meta = state.get("securities", {}).get(security)
    if meta is None:
        return False
    release_date = meta.get("release_date")
    if release_date is None:
        return False
    return state["as_of"] >= release_date


def _deliverable(state, security):
    """A security is deliverable iff it is not held back by an unexpired
    transfer restriction: either not restricted, or the restriction is released.
    """
    return (not _restricted(state, security)) or _released(state, security)


def _position(state, party, security):
    return state["positions"].get(party, {}).get(security, 0)


def _set_position(state, party, security, value):
    state["positions"].setdefault(party, {})[security] = value


def _cash(state, party):
    return state["cash"].get(party, 0)


def settle_cycle(state, trades):
    """Settle a cycle of matched trades and return one result per trade.

    Mutates `state` in place: settling a trade moves securities and cash exactly
    as the design's settle action ensures. Trades are settled to a fixpoint,
    since a deliverer's position can GROW mid-cycle when it receives a security,
    making an earlier-deferred trade fittable later.
    """
    settled = {t["id"]: False for t in trades}

    def guard(t):
        # requires not settled(t)
        if settled[t["id"]]:
            return False
        deliverer = t["deliverer"]
        security = t["security"]
        # requires position(deliverer, instrument) >= quantity  (full amount)
        available = _position(state, deliverer, security)
        if available < t["quantity"]:
            return False
        # requires the instrument is deliverable
        if not _deliverable(state, security):
            return False
        # requires earliest-deadline-first: t may not settle while a competing
        # trade u (same deliverer, same security) with a strictly earlier
        # deadline is still unsettled, deliverable, and would itself fit the
        # currently available position.
        for u in trades:
            if u["id"] == t["id"]:
                continue
            if (u["deliverer"] == deliverer
                    and u["security"] == security
                    and not settled[u["id"]]
                    and u["deadline"] < t["deadline"]
                    and _deliverable(state, u["security"])):
                if not (available < u["quantity"]):
                    return False
        return True

    def apply(t):
        deliverer = t["deliverer"]
        receiver = t["receiver"]
        security = t["security"]
        quantity = t["quantity"]
        consideration = t["cash"]
        # securities move deliverer -> receiver
        _set_position(state, deliverer, security,
                      _position(state, deliverer, security) - quantity)
        _set_position(state, receiver, security,
                      _position(state, receiver, security) + quantity)
        # cash moves receiver -> deliverer
        state["cash"][deliverer] = _cash(state, deliverer) + consideration
        state["cash"][receiver] = _cash(state, receiver) - consideration
        settled[t["id"]] = True

    # Settle to a fixpoint. Scanning in arrival order settles competing trades
    # with equal deadlines in arrival order (the design's stated fallback);
    # the deadline guard keeps earlier-deadline trades ahead of later ones.
    changed = True
    while changed:
        changed = False
        for t in trades:
            if guard(t):
                apply(t)
                changed = True

    results = []
    for t in trades:
        if settled[t["id"]]:
            results.append({
                "id": t["id"],
                "status": "settled",
                "settled_qty": t["quantity"],
                "outstanding_qty": 0,
                "reason": "settled",
            })
        elif not _deliverable(state, t["security"]):
            # Held back by an unexpired transfer restriction — the lock-up rule.
            results.append({
                "id": t["id"],
                "status": "rejected",
                "settled_qty": 0,
                "outstanding_qty": t["quantity"],
                "reason": "transfer restriction unexpired",
            })
        else:
            # Deliverable but the full quantity was not available (all-or-nothing).
            results.append({
                "id": t["id"],
                "status": "deferred",
                "settled_qty": 0,
                "outstanding_qty": t["quantity"],
                "reason": "insufficient position",
            })
    return results


def pledge_collateral(state, party, security, qty):
    """Pledge a position as collateral.

    The design states one rule about collateral: a restricted position must
    never be pledged (invariant no_restricted_collateral). So a pledge of a
    security under an unexpired restriction is refused; otherwise it is accepted.
    The design states no other constraint on pledging.
    """
    if _restricted(state, security) and not _released(state, security):
        return {"status": "refused"}
    return {"status": "accepted"}
