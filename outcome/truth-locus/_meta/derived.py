"""Variation: DERIVED-VALUE STALENESS (cross-rule dependency). Rule B is defined relative to A (e.g.
the overdraft buffer is twice the minimum balance). The relation and a concrete B value are stated
once (B = k * A_old). Later A changes; B is never restated. In prose the stale B value sits there,
now inconsistent with the relation and the new A. Query 'current B?'. GT = k * A_current.

Two things to learn: (1) does the model recompute from the stated relation (right) or trust the stale
stated value (wrong)? (2) the CHECKER demonstration: with B = k*A as an invariant, changing A is
flagged by `allium analyse` if B is not updated -- the maintenance-time value the answering metric
cannot show. Control: A never changes (B stable)."""
import os, sys, random, json
import concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scaled import ask, matches

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "derived_results.jsonl")

# (base_name, derived_name, k, relation_phrase, unit)
DEPS = [
    ("minimum balance", "overdraft buffer", 2, "twice the minimum balance", "GBP"),
    ("standard daily limit", "premium daily limit", 4, "four times the standard daily limit", "GBP"),
    ("base savings rate", "loyalty savings rate", 2, "double the base savings rate", "bp"),
    ("standard notice period", "priority notice period", 3, "three times the standard notice period", "days"),
    ("base transfer fee", "express transfer fee", 5, "five times the base transfer fee", "GBP"),
    ("core overdraft limit", "flex overdraft limit", 2, "twice the core overdraft limit", "GBP"),
]
DECOYS = ["mobile app timeout", "branch opening hours", "statement frequency", "card design refresh"]


def sym_of(unit): return "£" if unit == "GBP" else ""
def fmtv(v, unit): return f"£{v:,}" if unit == "GBP" else (f"{v} bp" if unit == "bp" else f"{v} {unit}")


def generate_derived(seed, n_dep, n_static, n_distractors):
    rng = random.Random(seed)
    memos, spec_lines, queries = [], [], []
    def add(y, m, d, t): memos.append(((y, m, d), t))
    # partition DEPS disjointly into the stale group and the static group (no rule appears twice)
    shuffled = rng.sample(DEPS, len(DEPS))
    stale_deps = shuffled[:n_dep]
    static_deps = shuffled[n_dep:n_dep + n_static]
    for i, (base, deriv, k, phrase, unit) in enumerate(stale_deps):
        a_old = rng.choice([10, 20, 25, 50, 100, 250, 500])
        a_new = rng.choice([x for x in [10, 20, 25, 50, 100, 250, 500] if x != a_old])
        add(2018 + i % 2, 2 + i % 10, 4, f"The {base} is {fmtv(a_old, unit)}.")
        add(2018 + i % 2, 3 + i % 9, 4, f"The {deriv} is {phrase}, currently {fmtv(k * a_old, unit)}.")
        add(2022, 6, 1, f"The {base} is changed to {fmtv(a_new, unit)}.")   # A changes; B not restated
        spec_lines.append(f"{base} = {fmtv(a_new, unit)}")
        spec_lines.append(f"{deriv} = {phrase} = {fmtv(k * a_new, unit)}")
        queries.append(dict(q=f"What is the current {deriv}? Give the value in force today.",
                            gt=fmtv(k * a_new, unit).replace(",", ""), category="derived_stale"))
    for i, (base, deriv, k, phrase, unit) in enumerate(static_deps):
        a = rng.choice([20, 50, 100])
        add(2019, 4, 4, f"The {base} is {fmtv(a, unit)}.")
        add(2019, 5, 4, f"The {deriv} is {phrase}, currently {fmtv(k * a, unit)}.")
        spec_lines.append(f"{base} = {fmtv(a, unit)}")
        spec_lines.append(f"{deriv} = {phrase} = {fmtv(k * a, unit)}")
        queries.append(dict(q=f"What is the current {deriv}? Give the value in force today.",
                            gt=fmtv(k * a, unit).replace(",", ""), category="derived_static"))
    pool = list(DECOYS); rng.shuffle(pool); di = 0
    target = n_distractors + 3 * n_dep + 2 * n_static
    while len(memos) < target:
        name = pool[di % len(pool)]; di += 1
        add(rng.choice([2019, 2020, 2021, 2023]), rng.randint(1, 12), rng.randint(1, 28),
            f"The {name} is reviewed each year.")
    memos.sort(key=lambda x: x[0])
    prose = ("PRODUCT POLICY LOG (chronological; full history, nothing removed).\n\n"
             + "\n".join(f"[{d[0]:04d}-{d[1]:02d}-{d[2]:02d}] {t}" for d, t in memos) + "\n")
    spec = ("CURRENT PRODUCT SPECIFICATION (authoritative; derived values recomputed from their base).\n\n"
            + "\n".join(sorted(set(spec_lines))) + "\n")
    return prose, spec, queries


def save(rec):
    with open(RESULTS, "a") as f:
        f.write(json.dumps(rec) + "\n")

def run_cell(seed, arm, model, n_dep, n_static, n_distractors):
    prose, spec, queries = generate_derived(seed, n_dep, n_static, n_distractors)
    ctx = prose if arm == "prose" else spec
    recs = []
    for qd in queries:
        a = ask(ctx, qd["q"], model)
        recs.append(dict(seed=seed, arm=arm, model=model, category=qd["category"],
                         gt=qd["gt"], answer=a, correct=matches(a, qd["gt"])))
    return recs

def main():
    open(RESULTS, "w").close()
    SEEDS = list(range(400, 410))
    tasks = [("prose", "opus", s) for s in SEEDS] + [("spec", "opus", s) for s in SEEDS[:4]]
    done = 0
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(run_cell, s, arm, model, 4, 2, 40): (arm, model, s) for (arm, model, s) in tasks}
        for fut in cf.as_completed(futs):
            arm, model, s = futs[fut]
            try:
                for rec in fut.result(): save(rec)
            except Exception as e:
                save(dict(seed=s, arm=arm, error=str(e)))
            done += 1
            print(f"[{done}/{len(tasks)}] {arm}/{model} seed={s}", flush=True)
    print("DONE")

if __name__ == "__main__":
    main()
