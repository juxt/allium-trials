"""Guessability illustration driver. Three arms (no-spec, prose, Allium) x N runs. Each agent gets
ONLY its arm document (the ticket) in an isolated run dir; it writes solution.py + test.py. We run
its own tests and our hidden 8-feature oracle ourselves. We report, per arm, how many GUESSABLE and
how many NON-GUESSABLE features each implementation exhibits. Zero-context by construction: fresh
`claude -p` from an isolated dir; answer files (oracle, reference) live here in _meta, never named to
the agent."""
import os, sys, subprocess, importlib.util, json, concurrent.futures as cf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import oracle as ORACLE

ROOT = os.path.abspath(os.path.join(HERE, "..", "runs"))
ARMS = {"nospec": "arms/nospec.md", "prose": "arms/prose.md", "allium": "arms/allium.md"}
MODEL = os.environ.get("FC_MODEL", "opus")
RUNS = int(os.environ.get("FC_RUNS", "3"))

AGENT_PROMPT = (
    "Read ticket.md in the current directory and carry out the task exactly. Create exactly two files "
    "here: solution.py and test.py (runnable with `python3 test.py`, exit 0 iff your tests pass). "
    "Run your tests and make sure they pass. Do not create any other files."
)

def load_account(rundir):
    path = os.path.join(rundir, "solution.py")
    if not os.path.exists(path):
        return None, "no solution.py"
    try:
        spec = importlib.util.spec_from_file_location(f"sol_{abs(hash(rundir))}", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception as e:
        return None, f"import error: {e}"
    if not hasattr(mod, "Account"):
        return None, "no Account class"
    return mod.Account, None

def run_one(arm, run_idx):
    rundir = os.path.join(ROOT, arm, f"r{run_idx}")
    os.makedirs(rundir, exist_ok=True)
    ticket = open(os.path.join(HERE, ARMS[arm])).read()
    open(os.path.join(rundir, "ticket.md"), "w").write(ticket)
    try:
        subprocess.run(["claude", "-p", AGENT_PROMPT, "--model", MODEL,
                        "--dangerously-skip-permissions"],
                       cwd=rundir, capture_output=True, text=True, timeout=600)
    except Exception as e:
        return dict(arm=arm, run=run_idx, error=f"spawn: {e}")
    res = dict(arm=arm, run=run_idx)
    tp = os.path.join(rundir, "test.py")
    if os.path.exists(tp):
        try:
            tr = subprocess.run(["python3", "test.py"], cwd=rundir, capture_output=True,
                                text=True, timeout=120)
            res["model_tests_green"] = (tr.returncode == 0)
        except Exception:
            res["model_tests_green"] = False
    else:
        res["model_tests_green"] = None
    Account, err = load_account(rundir)
    if Account is None:
        res["error"] = err
        res["guessable"] = {}; res["non_guessable"] = {}
        res["g"] = 0; res["n"] = 0
        return res
    sc = ORACLE.score(Account)
    res["guessable"] = sc["guessable"]; res["non_guessable"] = sc["non_guessable"]
    res["g"] = sum(sc["guessable"].values()); res["n"] = sum(sc["non_guessable"].values())
    return res

def main():
    tasks = [(a, r) for a in ARMS for r in range(1, RUNS + 1)]
    results = []
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(run_one, a, r): (a, r) for a, r in tasks}
        for fut in cf.as_completed(futs):
            a, r = futs[fut]
            try:
                res = fut.result()
            except Exception as e:
                res = dict(arm=a, run=r, error=str(e))
            results.append(res)
            print(f"[done] {a} r{r}: guessable={res.get('g')}/4 non_guessable={res.get('n')}/4 "
                  f"green={res.get('model_tests_green')} {res.get('error') or ''}", flush=True)
    results.sort(key=lambda x: (x["arm"], x["run"]))
    json.dump(results, open(os.path.join(HERE, "results.json"), "w"), indent=2, default=str)
    # summary table
    print("\n=== SUMMARY (mean features exhibited, out of 4 each) ===")
    print(f"{'arm':10} {'guessable/4':12} {'non-guessable/4':16} runs")
    for a in ARMS:
        rs = [r for r in results if r["arm"] == a and "g" in r]
        if not rs:
            continue
        gm = sum(r["g"] for r in rs) / len(rs)
        nm = sum(r["n"] for r in rs) / len(rs)
        print(f"{a:10} {gm:<12.2f} {nm:<16.2f} {len(rs)}")
    # per-feature breakdown (fraction of runs exhibiting each feature, per arm)
    print("\n=== per-feature (fraction of runs exhibiting the required behaviour) ===")
    feats = [f for f, _ in ORACLE.GUESSABLE] + [f for f, _ in ORACLE.NON_GUESSABLE]
    hdr = "feature".ljust(24) + "".join(a.ljust(10) for a in ARMS)
    print(hdr)
    for f in feats:
        strat = "guessable" if f in dict(ORACLE.GUESSABLE) else "non_guessable"
        row = f.ljust(24)
        for a in ARMS:
            rs = [r for r in results if r["arm"] == a and r.get(strat)]
            if rs:
                frac = sum(1 for r in rs if r[strat].get(f)) / len(rs)
                row += f"{frac:.2f}".ljust(10)
            else:
                row += "-".ljust(10)
        print(row)

if __name__ == "__main__":
    main()
