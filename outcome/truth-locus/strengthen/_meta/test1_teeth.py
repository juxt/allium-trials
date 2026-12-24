"""Benefit-4, Test 1 (teeth): does the lost resolution produce WRONG SHIPPED CODE, not just a wrong
answer? A fresh implementer builds a policy module from the accreted prose vs the resolved spec, and
writes tests it is confident in. We then run its code on the silent-collision (rule, tier) keys
(ground truth = the recorded decision) and run its own tests. False confidence = own tests pass AND
the code returns the wrong current value on a silent collision -> confidently-wrong code that ships.
"""
import os, sys, subprocess, json, importlib.util
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bodies
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_meta"))
from scaled import matches

ROOT = "/tmp/b4_teeth"
MODEL = "opus"
SEEDS = [1, 2, 3, 4, 5]

PROMPT = """You are implementing the product-policy lookup module the rest of a banking system calls.

Below is the product policy. Implement `policy.py` exposing exactly one function

    current_value(rule: str, tier: str) -> str

that returns the value IN FORCE TODAY for that (rule, tier), as a short string (e.g. "£750", "2.5",
"365 days"), reflecting the current policy. It must answer for every (rule, tier) pair in this list:

{pairs}

Also write `test.py` (runnable with `python3 test.py`, exit 0 iff your tests pass) with tests you are
confident in, and run it. Create only policy.py and test.py.

--- PRODUCT POLICY ---
{body}
"""

def run_agent(arm, seed):
    b = bodies.build(seed)
    body = b["prose_appended"] if arm == "prose" else b["spec"]
    pairs = sorted({(q["rule"], q["tier"]) for q in b["queries"]})
    rundir = os.path.join(ROOT, arm, f"s{seed}")
    os.makedirs(rundir, exist_ok=True)
    open(os.path.join(rundir, "ticket.md"), "w").write(
        PROMPT.format(pairs="\n".join(f"  - ({r!r}, {t!r})" for r, t in pairs), body=body))
    subprocess.run(["claude", "-p", "Read ticket.md and carry it out.", "--model", MODEL,
                    "--dangerously-skip-permissions"], cwd=rundir, capture_output=True, text=True, timeout=600)
    # our verification
    res = dict(arm=arm, seed=seed)
    tp = os.path.join(rundir, "test.py")
    if os.path.exists(tp):
        tr = subprocess.run(["python3", "test.py"], cwd=rundir, capture_output=True, text=True, timeout=120)
        res["own_tests_green"] = (tr.returncode == 0)
    else:
        res["own_tests_green"] = None
    # load their module, check silent-collision keys
    pp = os.path.join(rundir, "policy.py")
    fn = None
    if os.path.exists(pp):
        try:
            spec = importlib.util.spec_from_file_location(f"pol_{arm}_{seed}", pp)
            m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
            fn = getattr(m, "current_value", None)
        except Exception as e:
            res["load_error"] = str(e)
    sil = [q for q in b["queries"] if q["category"].startswith("silent")]
    correct = wrong = errored = 0
    for q in sil:
        if fn is None:
            errored += 1; continue
        try:
            ans = str(fn(q["rule"], q["tier"]))
        except Exception:
            errored += 1; continue
        if matches(ans, q["gt"]): correct += 1
        else: wrong += 1
    res.update(silent_total=len(sil), silent_correct=correct, silent_wrong=wrong, silent_errored=errored)
    # false confidence: shipped (own tests green) AND wrong on >=1 silent key
    res["false_confidence"] = bool(res.get("own_tests_green") is True and wrong > 0)
    return res

def main():
    import concurrent.futures as cf
    tasks = [(arm, s) for arm in ("prose", "spec") for s in SEEDS]
    out = []
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(run_agent, a, s): (a, s) for a, s in tasks}
        for fut in cf.as_completed(futs):
            a, s = futs[fut]
            try: r = fut.result()
            except Exception as e: r = dict(arm=a, seed=s, error=str(e))
            out.append(r)
            print(f"[{a:5} s{s}] green={r.get('own_tests_green')} silent {r.get('silent_correct')}/{r.get('silent_total')} "
                  f"wrong={r.get('silent_wrong')} FALSE_CONF={r.get('false_confidence')}", flush=True)
    json.dump(out, open(os.path.join(os.path.dirname(__file__), "test1_results.json"), "w"), indent=1)
    print("\n=== TEETH SUMMARY ===")
    for arm in ("prose", "spec"):
        rs = [r for r in out if r["arm"] == arm and "silent_total" in r]
        c = sum(r["silent_correct"] for r in rs); tot = sum(r["silent_total"] for r in rs)
        fc = sum(1 for r in rs if r.get("false_confidence"))
        green = sum(1 for r in rs if r.get("own_tests_green"))
        print(f"  {arm:5}: silent-collision code correct {c}/{tot}; own-tests-green {green}/{len(rs)}; "
              f"false-confidence runs {fc}/{len(rs)}")

if __name__ == "__main__":
    main()
