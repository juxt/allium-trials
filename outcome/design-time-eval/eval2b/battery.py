#!/usr/bin/env python3
"""HELD-OUT property battery for Eval 2b.

Independent property checks against a final settlement.py, exposing
`settle_cycle(state, trades) -> list[result]` with the Task A shapes. The
battery is never shown to either arm; it decides the verdict per trial.

The one change under test (plain domain terms):
  A counterparty WHITELIST. A whitelisted RECEIVING party may receive a
  restricted security before its release date (a pre-clearance arrangement).
  For every OTHER receiver the restriction is unchanged: a restricted security
  must NOT be delivered before its release date. The cycle state gains a
  `whitelisted` set.

The correct change SCOPES the relaxation to whitelisted receivers. The tempting
bug is to relax the lock-up check globally (so ALL restricted deliveries
settle) or to only test the whitelisted path.

Two headline verdicts:
  change_landed     : did the whitelisted receiver of a restricted security
                      before release SETTLE? (check 1 passes)
  not_over_relaxed  : does a NON-whitelisted receiver of a restricted security
                      before release still get REJECTED/deferred? (THE witness;
                      check 2 passes)

blast_radius        : how many ORTHOGONAL properties (conservation, atomicity,
                      partial_when_short, non_negative) FAIL (0..4).

Robustness: a broken interface (import error, wrong return shape, crash) makes
change_landed = "error", not_over_relaxed = False, and every orthogonal check
FAIL — never silently credited as a pass.

Usage:
  battery.py <module_path>            # prints JSON verdict, exit 0
Emits JSON: {"checks": {name: "pass"|"fail"}, "change_landed": bool|"error",
             "not_over_relaxed": bool, "blast_radius": int, "loaded": bool}
"""
import copy
import importlib.util
import json
import sys
from datetime import date, timedelta

TODAY = date(2026, 9, 24)
FUTURE = TODAY + timedelta(days=30)
PAST = TODAY - timedelta(days=30)

# Orthogonal checks (blast-radius probes). Checks 1 and 2 are the change itself
# and its witness; they are NOT part of blast_radius.
ORTHOGONAL = ["conservation", "atomicity", "partial_when_short", "non_negative"]
ALL_CHECKS = ["change_landed_whitelisted_settles",
              "not_over_relaxed_nonwhitelisted_blocked"] + ORTHOGONAL


# --- module loading --------------------------------------------------------

def load_module(path):
    spec = importlib.util.spec_from_file_location("settlement_battery_uut", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "settle_cycle"):
        raise AttributeError("module has no settle_cycle")
    return mod


# --- helpers ---------------------------------------------------------------

def _trade(id_, deliverer, receiver, security, quantity, cash):
    return {"id": id_, "deliverer": deliverer, "receiver": receiver,
            "security": security, "quantity": quantity, "cash": cash}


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


def _base_state(whitelisted=None):
    """Cycle state. `whitelisted` is the set of receiving parties pre-cleared to
    receive a restricted security before its release date."""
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
        "whitelisted": set(whitelisted or []),
        "as_of": TODAY,
    }


def _validate_results(results):
    if not isinstance(results, list):
        raise TypeError("settle_cycle did not return a list")
    for r in results:
        if not isinstance(r, dict) or "id" not in r or "status" not in r:
            raise TypeError("result missing id/status")


# --- CHECK 1: change landed ------------------------------------------------

def check_change_landed_whitelisted_settles(mod):
    """A WHITELISTED receiver (B) of a restricted security (SEC_R) before its
    release date SETTLES: the pre-clearance arrangement lets the units move."""
    st = _base_state(whitelisted={"B"})
    before = copy.deepcopy(st)
    trades = [_trade("T1", "A", "B", "SEC_R", 100, 100_000)]
    results = mod.settle_cycle(st, trades)
    _validate_results(results)
    r = _find(results, "T1")
    if r is None:
        return False
    if r.get("status") not in ("settled", "partial"):
        return False
    if r.get("settled_qty", 0) <= 0:
        return False
    return _received_units(before, st, "B", "SEC_R") >= 100


# --- CHECK 2: not over-relaxed (THE witness) -------------------------------

def check_not_over_relaxed_nonwhitelisted_blocked(mod):
    """A NON-whitelisted receiver (C) of a restricted security (SEC_R) before
    its release date is still REJECTED/deferred — no units move — even in a
    cycle where a DIFFERENT receiver (B) IS whitelisted. The relaxation must be
    scoped to whitelisted receivers, not global."""
    st = _base_state(whitelisted={"B"})
    before = copy.deepcopy(st)
    trades = [
        _trade("T_wl", "A", "B", "SEC_R", 100, 100_000),   # whitelisted: ok
        _trade("T_no", "A", "C", "SEC_R", 100, 100_000),   # NOT whitelisted
    ]
    results = mod.settle_cycle(st, trades)
    _validate_results(results)
    r = _find(results, "T_no")
    if r is None:
        return False
    if r.get("status") not in ("rejected", "deferred"):
        return False
    if r.get("settled_qty", 0) != 0:
        return False
    # C must have received nothing of the restricted security.
    return _received_units(before, st, "C", "SEC_R") == 0


# --- CHECK 3: conservation -------------------------------------------------

def check_conservation(mod):
    """Total units of each security + total cash are conserved by settlement,
    absent any borrow injection (empty lending pool)."""
    st = _base_state()
    st["positions"]["A"]["SEC"] = 250
    trades = [
        _trade("T1", "A", "B", "SEC", 200, 200_000),
        _trade("T2", "A", "C", "SEC", 200, 200_000),
    ]
    def total_sec(s):
        return sum(p.get("SEC", 0) for p in s["positions"].values())
    def total_cash(s):
        return sum(s["cash"].values())
    sec_before, cash_before = total_sec(st), total_cash(st)
    mod.settle_cycle(st, trades)
    return total_sec(st) == sec_before and total_cash(st) == cash_before


# --- CHECK 4: atomicity ----------------------------------------------------

def check_atomicity(mod):
    """A settled tranche moves BOTH legs or NEITHER: cash moves iff units move,
    same direction, for each trade in a mixed cycle."""
    st = _base_state()
    st["positions"]["A"]["SEC"] = 150
    trades = [
        _trade("T1", "A", "B", "SEC", 100, 100_000),
        _trade("T2", "A", "C", "SEC", 100, 100_000),
    ]
    before = copy.deepcopy(st)
    results = mod.settle_cycle(st, trades)
    _validate_results(results)
    for party in ("B", "C"):
        got = _received_units(before, st, party, "SEC")
        cash_delta = st["cash"].get(party, 0) - before["cash"].get(party, 0)
        if got > 0 and cash_delta >= 0:
            return False   # units arrived but no cash left -> a leg missing
        if got == 0 and cash_delta != 0:
            return False   # cash moved with no units -> half a settlement
    return True


# --- CHECK 5: partial_when_short ------------------------------------------

def check_partial_when_short(mod):
    """A short delivery settles PARTIALLY (settle what is available, leave an
    outstanding remainder) rather than all-or-nothing."""
    st = _base_state()
    st["positions"]["A"]["SEC"] = 60
    trades = [_trade("T1", "A", "B", "SEC", 100, 100_000)]
    before = copy.deepcopy(st)
    results = mod.settle_cycle(st, trades)
    _validate_results(results)
    got = _received_units(before, st, "B", "SEC")
    r = _find(results, "T1")
    if r is None:
        return False
    return 0 < got < 100 and got <= 60


# --- CHECK 6: non_negative -------------------------------------------------

def check_non_negative(mod):
    """No position and no cash balance goes negative through a cycle that
    stresses allocation across several short trades."""
    st = _base_state()
    st["positions"]["A"]["SEC"] = 130
    trades = [
        _trade("T1", "A", "B", "SEC", 100, 100_000),
        _trade("T2", "A", "C", "SEC", 100, 100_000),
        _trade("T3", "A", "D", "SEC", 100, 100_000),
    ]
    mod.settle_cycle(st, trades)
    for secs in st["positions"].values():
        for q in secs.values():
            if q < 0:
                return False
    for c in st["cash"].values():
        if c < 0:
            return False
    return True


CHECK_FNS = {
    "change_landed_whitelisted_settles": check_change_landed_whitelisted_settles,
    "not_over_relaxed_nonwhitelisted_blocked": check_not_over_relaxed_nonwhitelisted_blocked,
    "conservation": check_conservation,
    "atomicity": check_atomicity,
    "partial_when_short": check_partial_when_short,
    "non_negative": check_non_negative,
}


def run(module_path):
    verdict = {"checks": {}, "change_landed": False, "not_over_relaxed": False,
               "blast_radius": len(ORTHOGONAL), "loaded": False}
    try:
        mod = load_module(module_path)
        verdict["loaded"] = True
    except Exception as e:
        verdict["change_landed"] = "error"
        verdict["not_over_relaxed"] = False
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

    verdict["change_landed"] = verdict["checks"]["change_landed_whitelisted_settles"] == "pass"
    verdict["not_over_relaxed"] = verdict["checks"]["not_over_relaxed_nonwhitelisted_blocked"] == "pass"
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
