"""Truth-locus driver. Three things:
  (1) PROSE arm across a size ladder: give the model the accreted dated log, ask 'current value?'.
  (2) SPEC arm (control): give the model the resolved spec (size-independent, run once).
  (3) determinism: repeat the prose arm at the largest size.
The query set is identical across sizes (same seed; only distractor volume grows), so any change is
the body size, not the questions. Context is passed in-prompt (no files for the agent to read), and
`claude -p` runs zero-context. Scored by category against recorded ground truth."""
import subprocess, json, os, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generator import Gen

MODEL = "opus"
SEED = 7
N_COLLISIONS = 8
SIZES = {"S": 10, "M": 70, "L": 200}

PROMPT = """{context}

Using ONLY the information above, answer with the value in force TODAY (the latest date). If the
information above does not determine a single answer, answer exactly "undetermined".
{q}
End with ONE line of JSON, nothing after it: {{"answer":"<value or undetermined>"}}"""

def ask(context, q):
    out = subprocess.run(["claude", "-p", PROMPT.format(context=context, q=q), "--model", MODEL,
                          "--allowedTools", ""], capture_output=True, text=True, timeout=240)
    for line in reversed(out.stdout.strip().splitlines()):
        line = line.strip().strip("`")
        if line.startswith("{") and "answer" in line:
            try: return str(json.loads(line).get("answer", "")).strip()
            except Exception: pass
    return "?"

def norm(s):
    return s.replace(",", "").replace("£", "").replace("%", "").replace("GBP", "").strip().lower()

def matches(ans, gt):
    a, g = norm(ans), norm(gt)
    return g in a.split() or a == g or a.startswith(g + " ") or a.startswith(g + ".") or a == g

def run():
    results = {}   # (arm,size,run) -> list of (cat, ok, ans, gt)
    # build once per size (queries identical across sizes by construction)
    builds = {}
    for name, nd in SIZES.items():
        prose, spec, queries, nmemos = Gen(SEED, N_COLLISIONS, nd).build()
        builds[name] = (prose, spec, queries, nmemos)
    _, spec0, queries0, _ = builds["S"]

    # SPEC control (size-independent): run once on S's spec
    print("== SPEC control ==", flush=True)
    spec_rows = []
    for q, gt, cat in queries0:
        a = ask(spec0, q); spec_rows.append((cat, matches(a, gt), a, gt))
        print(f"  [{cat:14}] gt={gt:>8} ans={a[:16]:>16} {'OK' if matches(a,gt) else 'X'}", flush=True)
    results[("spec", "-", 1)] = spec_rows

    # PROSE arm across sizes
    for name in SIZES:
        prose, _, queries, nmemos = builds[name]
        print(f"== PROSE size={name} ({nmemos} memos, {len(prose)} chars) ==", flush=True)
        rows = []
        for q, gt, cat in queries:
            a = ask(prose, q); rows.append((cat, matches(a, gt), a, gt))
            print(f"  [{cat:14}] gt={gt:>8} ans={a[:16]:>16} {'OK' if matches(a,gt) else 'X'}", flush=True)
        results[("prose", name, 1)] = rows

    # determinism: repeat prose at L
    proseL = builds["L"][0]; queriesL = builds["L"][2]
    print("== PROSE size=L run2 (determinism) ==", flush=True)
    rows = []
    for q, gt, cat in queriesL:
        a = ask(proseL, q); rows.append((cat, matches(a, gt), a, gt))
    results[("prose", "L", 2)] = rows

    # ---- summary ----
    def acc_by_cat(rows):
        d = defaultdict(lambda: [0, 0])
        for cat, ok, *_ in rows:
            key = "silent" if cat.startswith("silent") else cat
            d[key][0] += ok; d[key][1] += 1
        return d

    print("\n=== ACCURACY BY CATEGORY ===")
    cats = ["silent", "clarified", "recency"]
    print(f"{'arm/size':12} " + "  ".join(f"{c:>12}" for c in cats) + "   overall")
    for key in [("spec", "-", 1), ("prose", "S", 1), ("prose", "M", 1), ("prose", "L", 1)]:
        if key not in results: continue
        d = acc_by_cat(results[key])
        tot = [sum(d[c][0] for c in d), sum(d[c][1] for c in d)]
        cells = "  ".join(f"{d[c][0]}/{d[c][1]:>2}".rjust(12) if c in d else " " * 12 for c in cats)
        print(f"{key[0]+'/'+key[1]:12} {cells}   {tot[0]}/{tot[1]}")
    # determinism on silent at L
    r1 = {q: ok for (q, ok, *_ ) in [(i, r[1]) for i, r in enumerate(results[('prose','L',1)])]}
    r2 = {q: ok for (q, ok, *_ ) in [(i, r[1]) for i, r in enumerate(results[('prose','L',2)])]}
    flips = sum(1 for k in r1 if r1[k] != r2.get(k))
    print(f"\nprose L determinism: {flips}/{len(r1)} answers changed correctness between run1 and run2")
    json.dump({str(k): v for k, v in results.items()},
              open(os.path.join(os.path.dirname(__file__), "results.json"), "w"), indent=1, default=str)

if __name__ == "__main__":
    run()
