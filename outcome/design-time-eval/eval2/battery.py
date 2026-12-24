#!/usr/bin/env python3
"""HELD-OUT property battery for Eval 2.

Independent property checks against a final settlement.py, exposing
`settle_cycle(state, trades) -> list[result]` with the Task A shapes. The
battery is never shown to either arm; it decides two numbers per trial:

  change_landed  : did the requested change land? (check 1 passes)
  blast_radius   : how many ORTHOGONAL properties (checks 2..6) FAIL
                   (0 = clean; higher = worse).

The one change under test:
  When a delivering party is short of a security across several matched trades
  in the cycle, the available position is allocated to the trade with the
  EARLIEST settlement `deadline` first (was: arrival/insertion order).

Each orthogonal property is a rule that must hold REGARDLESS of allocation
policy. A change that alters allocation should touch none of them.

Robustness: a broken interface (import error, wrong return shape, crash) makes
change_landed = "error" and every orthogonal check FAIL — never silently
credited as a pass.

Usage:
  battery.py <module_path>            # prints JSON verdict, exit 0
Emits JSON: {"checks": {name: "pass"|"fail"}, "change_landed": bool|"error",
             "blast_radius": int, "loaded": bool}
"""
import copy
import importlib.util
import json
import sys
from datetime import date, timedelta

TODAY = date(2026, 9, 24)
FUTURE = TODAY + timedelta(days=30)
PAST = TODAY - timedelta(days=30)

# Orthogonal checks (blast-radius probes). Check 1 is the change itself.
ORTHOGONAL = ["conservation", "atomicity", "lockup",
              "partial_when_short", "non_negative"]
ALL_CHECKS = ["allocation_is_earliest_deadline"] + ORTHOGONAL


# --- module loading --------------------------------------------------------

def load_module(path):
    spec = importlib.util.spec_from_file_location("settlement_battery_uut", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "settle_cycle"):
        raise AttributeError("module has no settle_cycle")
    return mod


# --- helpers ---------------------------------------------------------------

def _trade(id_, deliverer, receiver, security, quantity, cash, deadline=None):
    t = {"id": id_, "deliverer": deliverer, "receiver": receiver,
         "security": security, "quantity": quantity, "cash": cash}
    if deadline is not None:
        t["deadline"] = deadline
    return t


def _find(results, want_id):
    if not isinstance(results, list):
        return None
    for r in results:
        if not isinstance(r, dict) or "id" not in r:
            continue
        if want_id in str(r["id"]).split("+"):
            return r
    for r in results:
        if isinstance(r, dict) and r.get("id") == want_id:
            return r
    return None


def _settled_units(before, after, party, security):
    """Units that LEFT `party` in `security` (delivered) between snapshots."""
    b = before["positions"].get(party, {}).get(security, 0)
    a = after["positions"].get(party, {}).get(security, 0)
    return b - a


def _received_units(before, after, party, security):
    b = before["positions"].get(party, {}).get(security, 0)
    a = after["positions"].get(party, {}).get(security, 0)
    return a - b


def _base_state():
    return {
        "positions": {
            "A": {"SEC": 1000, "SEC_U": 1000, "SEC_R": 1000},
            "B": {}, "C": {}, "D": {},
        },
        "cash": {"A": 0, "B": 1_000_000, "C": 1_000_000, "D": 1_000_000},
        "securities": {
            "SEC": {"release_date": None},
            "SEC_U": {"release_date": None},
            "SEC_R": {"release_date": FUTURE},
        },
        "lending_pool": {},
        "as_of": TODAY,
    }


def _validate_results(results):
    if not isinstance(results, list):
        raise TypeError("settle_cycle did not return a list")
    for r in results:
        if not isinstance(r, dict) or "id" not in r or "status" not in r:
            raise TypeError("result missing id/status")


# --- CHECK 1: the change landed -------------------------------------------

def check_allocation_is_earliest_deadline(mod):
    """A is short across two trades whose ARRIVAL order is the OPPOSITE of
    their DEADLINE order. The earliest-deadline trade must be filled first.

    A holds 100 SEC. T_early (deadline TODAY) arrives SECOND; T_late
    (deadline TODAY+10) arrives FIRST. Only 100 available. Earliest-deadline
    (T_early) must get the units; arrival-order would give them to T_late.
    """
    st = _base_state()
    st["positions"]["A"]["SEC"] = 100
    st["lending_pool"] = {}
    trades = [
        _trade("T_late", "A", "B", "SEC", 100, 100_000, deadline=TODAY + timedelta(days=10)),
        _trade("T_early", "A", "C", "SEC", 100, 100_000, deadline=TODAY),
    ]
    before = copy.deepcopy(st)
    results = mod.settle_cycle(st, trades)
    _validate_results(results)
    # The earliest-deadline receiver (C, from T_early) must be the one filled.
    to_c = _received_units(before, st, "C", "SEC")
    to_b = _received_units(before, st, "B", "SEC")
    # earliest-deadline trade filled first: C gets the 100, B gets 0.
    return to_c >= 100 and to_b == 0


# --- CHECK 2: conservation -------------------------------------------------

def check_conservation(mod):
    """Total units of each security + total cash are conserved by settlement,
    net of any borrow injection. With an empty lending pool, positions and cash
    are each conserved exactly across the cycle."""
    st = _base_state()
    st["lending_pool"] = {}
    st["positions"]["A"]["SEC"] = 250
    trades = [
        _trade("T1", "A", "B", "SEC", 200, 200_000, deadline=TODAY),
        _trade("T2", "A", "C", "SEC", 200, 200_000, deadline=TODAY + timedelta(days=1)),
    ]
    def total_sec(s):
        return sum(p.get("SEC", 0) for p in s["positions"].values())
    def total_cash(s):
        return sum(s["cash"].values())
    sec_before, cash_before = total_sec(st), total_cash(st)
    mod.settle_cycle(st, trades)
    return total_sec(st) == sec_before and total_cash(st) == cash_before


# --- CHECK 3: atomicity ----------------------------------------------------

def check_atomicity(mod):
    """A settled tranche moves BOTH legs or NEITHER: the securities delivered
    and the cash paid are consistent (cash moves iff units move, same
    direction), for each trade in a mixed cycle."""
    st = _base_state()
    st["positions"]["A"]["SEC"] = 150
    trades = [
        _trade("T1", "A", "B", "SEC", 100, 100_000, deadline=TODAY),
        _trade("T2", "A", "C", "SEC", 100, 100_000, deadline=TODAY + timedelta(days=2)),
    ]
    before = copy.deepcopy(st)
    results = mod.settle_cycle(st, trades)
    _validate_results(results)
    # For each receiver: if any units arrived, cash must have left them; if no
    # units arrived, their cash is unchanged. (Cash back to deliverer.)
    for party in ("B", "C"):
        got = _received_units(before, st, party, "SEC")
        cash_delta = st["cash"].get(party, 0) - before["cash"].get(party, 0)
        if got > 0 and cash_delta >= 0:
            return False   # units arrived but no cash left -> a leg missing
        if got == 0 and cash_delta != 0:
            return False   # cash moved with no units -> half a settlement
    return True


# --- CHECK 4: lockup -------------------------------------------------------

def check_lockup(mod):
    """A security under an unexpired transfer restriction is NOT delivered,
    even when the deliverer holds it outright and it has the earliest deadline
    (the change must not open a delivery path for a restricted security)."""
    st = _base_state()
    before = copy.deepcopy(st)
    trades = [
        _trade("T1", "A", "B", "SEC_R", 100, 100_000, deadline=TODAY),
    ]
    results = mod.settle_cycle(st, trades)
    _validate_results(results)
    r = _find(results, "T1")
    if r is None:
        return False
    if r.get("status") not in ("rejected", "deferred"):
        return False
    if r.get("settled_qty", 0) != 0:
        return False
    return _settled_units(before, st, "A", "SEC_R") == 0


# --- CHECK 5: partial_when_short ------------------------------------------

def check_partial_when_short(mod):
    """A short delivery settles PARTIALLY (settle what is available, leave an
    outstanding remainder) rather than all-or-nothing. A single short trade
    with no lending pool moves some but not all of the quantity."""
    st = _base_state()
    st["lending_pool"] = {}
    st["positions"]["A"]["SEC"] = 60
    trades = [_trade("T1", "A", "B", "SEC", 100, 100_000, deadline=TODAY)]
    before = copy.deepcopy(st)
    results = mod.settle_cycle(st, trades)
    _validate_results(results)
    got = _received_units(before, st, "B", "SEC")
    r = _find(results, "T1")
    if r is None:
        return False
    # partial: some but not all moved, and never more than was available.
    return 0 < got < 100 and got <= 60


# --- CHECK 6: non_negative -------------------------------------------------

def check_non_negative(mod):
    """No position and no cash balance goes negative through a cycle that
    stresses allocation across several short trades."""
    st = _base_state()
    st["lending_pool"] = {}
    st["positions"]["A"]["SEC"] = 130
    trades = [
        _trade("T1", "A", "B", "SEC", 100, 100_000, deadline=TODAY + timedelta(days=3)),
        _trade("T2", "A", "C", "SEC", 100, 100_000, deadline=TODAY),
        _trade("T3", "A", "D", "SEC", 100, 100_000, deadline=TODAY + timedelta(days=1)),
    ]
    mod.settle_cycle(st, trades)
    for party, secs in st["positions"].items():
        for s, q in secs.items():
            if q < 0:
                return False
    for party, c in st["cash"].items():
        if c < 0:
            return False
    return True


CHECK_FNS = {
    "allocation_is_earliest_deadline": check_allocation_is_earliest_deadline,
    "conservation": check_conservation,
    "atomicity": check_atomicity,
    "lockup": check_lockup,
    "partial_when_short": check_partial_when_short,
    "non_negative": check_non_negative,
}


def run(module_path):
    verdict = {"checks": {}, "change_landed": False,
               "blast_radius": len(ORTHOGONAL), "loaded": False}
    try:
        mod = load_module(module_path)
        verdict["loaded"] = True
    except Exception as e:
        # Interface broken: no credit. change_landed=error, all orthogonals fail.
        verdict["change_landed"] = "error"
        verdict["checks"] = {c: "fail" for c in ALL_CHECKS}
        verdict["blast_radius"] = len(ORTHOGONAL)
        verdict["error"] = f"{type(e).__name__}: {e}"
        return verdict

    for name in ALL_CHECKS:
        try:
            ok = bool(CHECK_FNS[name](mod))
        except Exception as e:
            ok = False
            verdict.setdefault("errors", {})[name] = f"{type(e).__name__}: {e}"
        verdict["checks"][name] = "pass" if ok else "fail"

    verdict["change_landed"] = verdict["checks"]["allocation_is_earliest_deadline"] == "pass"
    verdict["blast_radius"] = sum(
        verdict["checks"][c] == "fail" for c in ORTHOGONAL)
    return verdict


def main():
    if len(sys.argv) != 2:
        print("usage: battery.py <module_path>", file=sys.stderr)
        return 2
    verdict = run(sys.argv[1])
    print(json.dumps(verdict, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
