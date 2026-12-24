"""Benefit-4, Test 2 (mechanism isolation): is the value formality, or edit-in-place discipline?
Ask the same 'value in force today?' question against three renderings of the SAME policy: the
resolved spec, a well-maintained current-state PROSE doc (edit-in-place, tiers colocated), and the
append-only PROSE log. If spec == prose_current == ~100% on silent collisions while prose_appended is
a coin-flip, the value is the accretion discipline, which the formal medium ENFORCES structurally and
prose only permits. That concedes 'well-kept prose reads fine' and relocates formality's value to
enforcement (see the enforcement demo at the end)."""
import os, sys, subprocess, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bodies
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_meta"))
from scaled import ask, matches

MODEL = "opus"
SEEDS = [1, 2, 3, 4, 5, 6]
ARMS = ["spec", "prose_current", "prose_appended"]

def main():
    import concurrent.futures as cf
    rows = []
    def one(arm, seed):
        b = bodies.build(seed)
        ctx = b[arm]
        out = []
        for q in b["queries"]:
            a = ask(ctx, q["q"], MODEL)
            out.append(dict(arm=arm, seed=seed, category=q["category"], correct=matches(a, q["gt"])))
        return out
    tasks = [(arm, s) for arm in ARMS for s in SEEDS]
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(one, a, s): (a, s) for a, s in tasks}
        for fut in cf.as_completed(futs):
            a, s = futs[fut]
            try: rows.extend(fut.result())
            except Exception as e: print("ERR", a, s, e)
            print(f"done {a} s{s}", flush=True)
    json.dump(rows, open(os.path.join(os.path.dirname(__file__), "test2_results.json"), "w"), indent=1)
    def acc(arm, catpred):
        xs = [r["correct"] for r in rows if r["arm"] == arm and catpred(r["category"])]
        return f"{sum(xs)}/{len(xs)}=" + (f"{sum(xs)/len(xs):.2f}" if xs else "na")
    print("\n=== MECHANISM ISOLATION ===")
    print(f"{'arm':16} {'silent':>12} {'clarified':>12} {'recency':>12}")
    for arm in ARMS:
        print(f"{arm:16} {acc(arm, lambda c: c.startswith('silent')):>12} "
              f"{acc(arm, lambda c: c=='clarified'):>12} {acc(arm, lambda c: c=='recency'):>12}")

if __name__ == "__main__":
    main()
