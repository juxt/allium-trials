"""Tier-1 benchmark: monitor the loan-schedule 'running system' at scale.

Corpus: a grid of loans (principal x annual rate x term). For each we produce a trace and run the
shipped `allium monitor` against the loan spec. First, the CLEAN corpus measures specificity (the
false-alarm rate must be ~0 at the currency's rounding tolerance). Then each FAULT class is injected
and we measure per-class sensitivity (fraction of runs the monitor flags), detection latency (first
period index of a violation), and which invariant fired.

Fully deterministic and model-free."""
import subprocess, json, os, sys
from decimal import Decimal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E

ALLIUM = "/Users/hgarner/code/allium-tools/target/debug/allium"
HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = os.path.join(HERE, "loan_schedule.allium")
TOL = "0.02"   # two pence: the currency rounding scale; honest tolerance for correct schedules

PRINCIPALS = [12000, 50000, 120000, 250000, 500000]
RATES = [3.0, 6.0, 9.9, 15.0]
TERMS = [6, 12, 24, 36]

CONFIG_FAULTS = {
    "config_truncate_rounding": {"rounding": "down"},                 # deployed with wrong rounding
    "config_wrong_scale_pounds": {"scale": Decimal("1")},             # rounds to whole pounds
    "config_wrong_rate": {"rate_factor_override": Decimal("0.0055")}, # wrong rate table loaded
}
ADAPTER_FAULTS = ["adapter_offbyone_balance", "adapter_unit_pence_on_interest",
                  "adapter_sign_flip_principal", "adapter_transpose_emi_interest"]
PATH_FAULTS = ["unspecified_waive_interest", "unspecified_manual_topup"]
DRIFT_FAULTS = ["drift_cached_balance", "drop_period"]


def monitor(trace_text):
    tf = "/tmp/ms_trace.txt"
    open(tf, "w").write(trace_text)
    out = subprocess.run([ALLIUM, "monitor", SPEC, tf, "--tol", TOL],
                         capture_output=True, text=True, timeout=60)
    try:
        return json.loads(out.stdout)
    except Exception:
        return None


def violated(j):
    if j is None:
        return None, None, None
    if j.get("ok") is True:
        return False, None, None
    # find the earliest violating period across failing invariants
    fired = [r for r in j.get("results", []) if not r.get("holds", True)]
    inv = ",".join(sorted(r["invariant"] for r in fired))
    # latency: parse the witness period index if present, else None
    lat = None
    for r in fired:
        w = r.get("witness", "")
        if "[p=p" in w:
            try:
                lat = int(w.split("[p=p")[1].split("]")[0])
                break
            except Exception:
                pass
    return True, inv, lat


def corpus():
    for p in PRINCIPALS:
        for rt in RATES:
            for t in TERMS:
                yield p, rt, t


def run():
    loans = list(corpus())
    print(f"corpus: {len(loans)} loans\n")

    # --- specificity: clean corpus ---
    fp = 0
    for p, rt, t in loans:
        sch = E.compute_schedule(p, rt, t)
        j = monitor(E.project(sch))
        v, inv, _ = violated(j)
        if v:
            fp += 1
            if fp <= 3:
                print(f"  [clean false-alarm] P={p} r={rt} n={t}: {inv}")
    print(f"CLEAN: {len(loans)-fp}/{len(loans)} pass  (false-alarm rate {fp/len(loans):.3f})\n")

    # --- sensitivity per fault class ---
    results = {}
    all_faults = ([("config", k, v) for k, v in CONFIG_FAULTS.items()]
                  + [("adapter", f, None) for f in ADAPTER_FAULTS]
                  + [("unspecified", f, None) for f in PATH_FAULTS]
                  + [("drift", f, None) for f in DRIFT_FAULTS])
    for cls, fault, cfg in all_faults:
        det = 0; lats = []; invs = {}
        for p, rt, t in loans:
            if cfg is not None:
                sch = E.compute_schedule(p, rt, t, cfg=cfg)
                trace = E.project(sch)
            else:
                sch = E.compute_schedule(p, rt, t)
                trace = E.project(sch, fault=fault)
            v, inv, lat = violated(monitor(trace))
            if v:
                det += 1
                if lat is not None:
                    lats.append(lat)
                invs[inv] = invs.get(inv, 0) + 1
        mean_lat = sum(lats) / len(lats) if lats else None
        results[fault] = dict(cls=cls, detected=det, total=len(loans),
                              mean_latency=mean_lat, invariants=invs)
        lat_s = f"{mean_lat:.1f}" if mean_lat is not None else "n/a"
        top_inv = max(invs, key=invs.get) if invs else "-"
        print(f"[{cls:11}] {fault:32} detect {det}/{len(loans)}  "
              f"latency~p{lat_s}  fires:{top_inv}")
    json.dump(results, open(os.path.join(HERE, "tier1_results.json"), "w"), indent=1, default=str)

    # --- summary by class ---
    print("\n=== SENSITIVITY BY CLASS ===")
    by = {}
    for f, r in results.items():
        by.setdefault(r["cls"], [0, 0])
        by[r["cls"]][0] += r["detected"]; by[r["cls"]][1] += r["total"]
    for cls, (d, n) in by.items():
        print(f"  {cls:12}: {d}/{n} = {d/n:.2f}")


if __name__ == "__main__":
    run()
