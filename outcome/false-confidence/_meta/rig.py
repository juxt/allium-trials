"""Test 4 / Source B: checker vs sampling on a mechanical mutant population.

Each behaviour is one guarded action that must preserve one linear invariant. We inject a fixed set
of mutation operators into BOTH the Python semantics and the equivalent Allium spec (in lockstep,
from one structured description), then ask three detectors whether each mutant can break the
invariant:

  - GROUND TRUTH: exhaustive integer grid search for a guard-passing, invariant-violating point.
  - PBT-uniform:  N random points, each coordinate uniform over a LARGE domain.
  - PBT-boundary: N points biased to coordinate edges and to relations between coordinates
                  (a home-grown stand-in for Hypothesis-style edge heuristics; no dependency).
  - CHECKER:      `allium analyse` on the mutant spec (LRA preservation).

We report, over the mutant population: on truly-violating mutants, the RECALL of each sampler vs the
checker; on non-violating mutants, the checker's FALSE-POSITIVE rate (LRA reasons over rationals, so
a real-only violation with no integer instance would show here). No detector is used to define
ground truth for another. Deterministic seed; no wall-clock, no network.
"""
import subprocess, json, os, sys

ALLIUM = "/Users/hgarner/code/allium-tools/target/debug/allium"
BIG = 10**6            # large domain for uniform sampling (makes thin violations rare)
GRID = 40             # exhaustive integer grid half-range for ground truth
N_PBT = 2000          # generous per-sampler budget

# --- tiny linear-expression algebra: expr = dict {varname: coef, "": const} ---
def ev(expr, st):
    return sum(c * (1 if v == "" else st[v]) for v, c in expr.items())

def add(e, k):        # add integer constant k
    e = dict(e); e[""] = e.get("", 0) + k; return e

def rel(relop, lhs, rhs, st):
    l, r = ev(lhs, st), ev(rhs, st)
    return {"<=": l <= r, "<": l < r, ">=": l >= r, ">": l > r, "==": l == r}[relop]

def expr_allium(e):
    parts = []
    for v, c in e.items():
        if c == 0: continue
        if v == "":
            parts.append(f"{c}")
        elif c == 1:
            parts.append(v)
        else:
            parts.append(f"{c} * {v}")
    return " + ".join(parts) if parts else "0"

# --- behaviours: state vars, param, invariant (lhs,relop,rhs), guard (lhs,relop,rhs), update ---
BEHAVIOURS = [
    dict(name="withdraw", state=["balance"], param="amt",
         inv=({"balance": 1}, ">=", {"": 0}),
         guard=({"amt": 1}, "<=", {"balance": 1}),
         update={"balance": {"balance": 1, "amt": -1}}),
    dict(name="capped_deposit", state=["balance", "cap"], param="amt",
         inv=({"balance": 1}, "<=", {"cap": 1}),
         guard=({"balance": 1, "amt": 1}, "<=", {"cap": 1}),
         update={"balance": {"balance": 1, "amt": 1}}),
    dict(name="min_balance_withdraw", state=["balance", "floor"], param="amt",
         inv=({"balance": 1}, ">=", {"floor": 1}),
         guard=({"amt": 1}, "<=", {"balance": 1, "floor": -1}),
         update={"balance": {"balance": 1, "amt": -1}}),
    dict(name="credit_limit_charge", state=["used", "limit"], param="req",
         inv=({"used": 1}, "<=", {"limit": 1}),
         guard=({"used": 1, "req": 1}, "<=", {"limit": 1}),
         update={"used": {"used": 1, "req": 1}}),
    # "hard" cases: the threshold is a CONSTANT deep in the domain, so the thin violation witness
    # sits at an interior value (balance=100, used+req=1001) that coordinate-edge heuristics miss.
    dict(name="min_balance_100", state=["balance"], param="amt",
         inv=({"balance": 1}, ">=", {"": 100}),
         guard=({"amt": 1}, "<=", {"balance": 1, "": -100}),
         update={"balance": {"balance": 1, "amt": -1}}),
    dict(name="cap_1000", state=["used"], param="req",
         inv=({"used": 1}, "<=", {"": 1000}),
         guard=({"used": 1, "req": 1}, "<=", {"": 1000}),
         update={"used": {"used": 1, "req": 1}}),
]

# --- mutation operators: transform (guard, update); labelled by construction, verified by grid ---
def mut_identity(g, u):    return g, u
def mut_rhs_plus1(g, u):   l, r, rhs = g; return (l, r, add(rhs, 1)), u        # loosen <= by 1 (thin)
def mut_rhs_plus3(g, u):   l, r, rhs = g; return (l, r, add(rhs, 3)), u        # loosen by 3
def mut_rhs_minus1(g, u):  l, r, rhs = g; return (l, r, add(rhs, -1)), u       # tighten (safe)
def mut_relop_lt(g, u):    l, r, rhs = g; return (l, "<", rhs), u              # <= -> < (safe)
def mut_drop_guard(g, u):  return None, u                                     # keep only amt>0 (fat)
def mut_relop_flip(g, u):  l, r, rhs = g; return (l, ">=", rhs), u            # <= -> >= (fat)

MUTATORS = [("identity", mut_identity), ("rhs_plus1", mut_rhs_plus1),
            ("rhs_plus3", mut_rhs_plus3), ("rhs_minus1", mut_rhs_minus1),
            ("relop_lt", mut_relop_lt), ("drop_guard", mut_drop_guard),
            ("relop_flip", mut_relop_flip)]

# --- semantics of a (guard, update) mutant ---
def guard_passes(guard, st, param):
    if st[param] <= 0: return False                 # implicit amt>0 always kept
    if guard is None: return True
    l, r, rhs = guard
    return rel(r, l, rhs, st)

def step(update, st):
    new = dict(st)
    for v, e in update.items():
        new[v] = ev(e, st)
    return new

def inv_holds(inv, st):
    l, r, rhs = inv
    return rel(r, l, rhs, st)

# --- LCG for reproducibility (no Math.random equivalent needed; fixed seed) ---
class LCG:
    def __init__(s, seed): s.s = seed & 0x7fffffff
    def nxt(s): s.s = (1103515245 * s.s + 12345) & 0x7fffffff; return s.s
    def r(s, lo, hi): return lo + s.nxt() % (hi - lo + 1)

# --- detectors ---
def _maxconst(beh, guard):
    vals = [abs(beh["inv"][0].get("", 0)), abs(beh["inv"][2].get("", 0))]
    if guard is not None:
        vals += [abs(guard[0].get("", 0)), abs(guard[2].get("", 0))]
    for e in beh["update"].values():
        vals.append(abs(e.get("", 0)))
    return max(vals)

def ground_truth(beh, guard, update):
    """exhaustive integer-grid search for a guard-passing, invariant-violating point. Grid range is
    scaled to the behaviour's threshold constants so interior witnesses (e.g. balance=100) are in
    range; kept cheap because behaviours with big constants have few dimensions."""
    dims = beh["state"] + [beh["param"]]
    idx = [0] * len(dims)
    lo, hi = -5, _maxconst(beh, guard) + GRID
    while True:
        st = {d: lo + idx[i] for i, d in enumerate(dims)}
        if guard_passes(guard, st, beh["param"]):
            if not inv_holds(beh["inv"], step(update, st)):
                return st                       # witness
        # increment odometer
        j = 0
        while j < len(idx):
            idx[j] += 1
            if lo + idx[j] <= hi: break
            idx[j] = 0; j += 1
        if j == len(idx): return None

def pbt_uniform(beh, guard, update, rng):
    dims = beh["state"] + [beh["param"]]
    for _ in range(N_PBT):
        st = {d: rng.r(0, BIG) for d in dims}
        if guard_passes(guard, st, beh["param"]) and not inv_holds(beh["inv"], step(update, st)):
            return st
    return None

def pbt_boundary(beh, guard, update, rng):
    """edge-biased: each coord from {0,1,2, near another coord, small, large-edge, random}."""
    dims = beh["state"] + [beh["param"]]
    edges = [0, 1, 2, 3, BIG - 1, BIG]
    for _ in range(N_PBT):
        st = {}
        for d in dims:
            k = rng.r(0, 6)
            if k < 3:
                st[d] = edges[rng.r(0, len(edges) - 1)]
            elif k < 5 and st:                      # near an already-chosen coord (+/- small)
                base = st[list(st)[rng.r(0, len(st) - 1)]]
                st[d] = base + rng.r(-2, 2)
            else:
                st[d] = rng.r(0, 50)
        if guard_passes(guard, st, beh["param"]) and not inv_holds(beh["inv"], step(update, st)):
            return st
    return None

def make_spec(beh, guard, update, path):
    lines = ["-- allium: 4", f"component C_{beh['name']}"]
    for v in beh["state"]:
        lines.append(f"  observable state {v} : Int")
    il, ir, irhs = beh["inv"]
    lines.append(f"  invariant inv0 means {expr_allium(il)} {ir} {expr_allium(irhs)}")
    lines.append(f"  action act({beh['param']} : Int)")
    if guard is None:
        lines.append(f"    requires {beh['param']} > 0")
    else:
        gl, gr, grhs = guard
        lines.append(f"    requires {beh['param']} > 0 and {expr_allium(gl)} {gr} {expr_allium(grhs)}")
    ens = " and ".join(f"{v} = {expr_allium({(k if k=='' else ('old_'+k if k in beh['state'] else k)):c for k,c in e.items()})}"
                       for v, e in update.items())
    # old(...) wrapping: replace old_<statevar> tokens with old(<statevar>)
    for v in beh["state"]:
        ens = ens.replace(f"old_{v}", f"old({v})")
    lines.append(f"    ensures {ens}")
    lines.append("end")
    open(path, "w").write("\n".join(lines) + "\n")

def checker_refutes(beh, guard, update):
    path = f"/tmp/fc_{beh['name']}.allium"
    make_spec(beh, guard, update, path)
    try:
        out = subprocess.run([ALLIUM, "analyse", path], capture_output=True, text=True, timeout=60)
        j = json.loads(out.stdout)
    except Exception as e:
        return None, f"ERR:{e}"
    msgs = [d.get("message", "") for d in j.get("diagnostics", [])]
    broke = any("can break" in m for m in msgs)
    err = any(d.get("severity") == "error" for d in j.get("diagnostics", []))
    return (None if err else broke), ("|".join(m[:40] for m in msgs if "can break" in m or "error" in m.lower())[:80])

def main():
    rng = LCG(20260920)
    rows = []
    for beh in BEHAVIOURS:
        for mname, mut in MUTATORS:
            guard, update = mut(beh["guard"], beh["update"])
            gt = ground_truth(beh, guard, update)
            violating = gt is not None
            u = pbt_uniform(beh, guard, update, rng) is not None
            b = pbt_boundary(beh, guard, update, rng) is not None
            chk, note = checker_refutes(beh, guard, update)
            rows.append(dict(beh=beh["name"], mut=mname, violating=violating,
                             gt_witness=gt, pbt_uniform=u, pbt_boundary=b, checker=chk, note=note))
    # tabulate
    print(f"{'behaviour':22} {'mutation':11} {'VIOL':5} {'uniform':7} {'boundary':8} {'checker':7}  note")
    for r in rows:
        def m(x): return {True: "HIT", False: "miss", None: "ERR"}[x]
        print(f"{r['beh']:22} {r['mut']:11} {str(r['violating']):5} {m(r['pbt_uniform']):7} "
              f"{m(r['pbt_boundary']):8} {m(r['checker']):7}  {r['note']}")
    # scoring on the two questions
    viol = [r for r in rows if r["violating"]]
    nonviol = [r for r in rows if not r["violating"]]
    def recall(key): return sum(1 for r in viol if r[key]) if viol else 0
    print("\n--- recall on truly-violating mutants (n=%d) ---" % len(viol))
    print(f"  PBT-uniform : {recall('pbt_uniform')}/{len(viol)}")
    print(f"  PBT-boundary: {recall('pbt_boundary')}/{len(viol)}")
    print(f"  checker     : {sum(1 for r in viol if r['checker'] is True)}/{len(viol)}")
    fp = sum(1 for r in nonviol if r["checker"] is True)
    print(f"\n--- checker false positives on non-violating mutants (n=%d): {fp} ---" % len(nonviol))
    print("  (a checker HIT on a VIOL=False row = LRA-over-rationals over-approximation)")
    # the money set: violations sampling missed but checker caught
    for tag, s in [("uniform", "pbt_uniform"), ("boundary", "pbt_boundary")]:
        gap = [r for r in viol if not r[s] and r["checker"] is True]
        print(f"\n  checker caught, PBT-{tag} MISSED (n={len(gap)}): "
              + ", ".join(f"{r['beh']}/{r['mut']}" for r in gap))
    json.dump(rows, open(os.path.join(os.path.dirname(__file__), "sourceB_results.json"), "w"),
              indent=2, default=str)

if __name__ == "__main__":
    main()
