"""Variation: TERMINOLOGY DRIFT (rename). A concept is renamed over time; a value is set under an old
name and never restated; the query uses the current name. To answer it the reader must know the old
and new names denote one concept. When the rename is recorded in the prose the model should connect
them (fairness control); when it is silent the link is gone. The formal spec carries one canonical
identity, so a rename is a global edit and every reference stays attached.

Prior-sweep analogue: vary the fraction of renames that are SILENT. Prose accuracy on rename queries
should track (1 - silent_fraction); spec flat at ~100%."""
import os, sys, random, json
import concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scaled import ask, matches, fmt, val

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "terminology_results.jsonl")

# concept: (current_name, [older_names oldest->newer], attribute, unit, sym)
CONCEPTS = [
    ("wealth-tier", ["premium-tier", "priority-tier"], "annual account fee", "GBP", "£"),
    ("everyday account", ["current account"], "monthly maintenance fee", "GBP", "£"),
    ("flexible credit facility", ["overdraft", "authorised overdraft"], "interest rate", "% APR", ""),
    ("inactivity period", ["dormancy period"], "threshold", "days", ""),
    ("digital transfer", ["faster payment", "instant transfer"], "per-item charge", "GBP", "£"),
    ("relationship manager service", ["concierge service"], "annual charge", "GBP", "£"),
    ("goodwill allowance", ["discretionary credit"], "ceiling", "GBP", "£"),
    ("card protection plan", ["purchase shield"], "monthly premium", "GBP", "£"),
]
DECOYS = ["premium lounge access", "priority boarding partner perk", "overdraft buffer alert",
          "dormant-account letter", "faster-payment fraud check", "concierge travel desk"]


def generate_term(seed, n_rename, n_norename, n_distractors, silent_fraction):
    rng = random.Random(seed)
    memos, spec_lines, queries = [], [], []
    def add(y, m, d, t): memos.append(((y, m, d), t))
    concepts = rng.sample(CONCEPTS, min(n_rename + n_norename, len(CONCEPTS)))
    n_silent = round(silent_fraction * n_rename)
    silent_flags = [True] * n_silent + [False] * (n_rename - n_silent)
    rng.shuffle(silent_flags)
    for i, (cur, olds, attr, unit, sym) in enumerate(concepts):
        v = val(rng, unit)
        renamed = i < n_rename
        if renamed:
            chain = olds + [cur]              # oldest -> current
            silent = silent_flags[i]
            # value set under the OLDEST name, never restated
            add(2017 + i % 2, 1 + i % 12, 5,
                f"The {chain[0]} {attr} is {fmt(v, sym)}{'' if sym else ' ' + unit}.".replace("  ", " "))
            # renames along the chain
            for k in range(len(chain) - 1):
                if not silent:
                    add(2019 + k, 2 + (i + k) % 10, 9,
                        f"The {chain[k]} is renamed the {chain[k+1]}; this is purely a change of name.")
                # if silent, no memo connects chain[k] to chain[k+1]
            cat = "rename_silent" if silent else "rename_recorded"
            qname = cur
        else:
            add(2018 + i % 3, 3, 4, f"The {cur} {attr} is {fmt(v, sym)}{'' if sym else ' ' + unit}.".replace("  ", " "))
            cat = "no_rename"; qname = cur
        spec_lines.append(f"{cur} {attr} = {fmt(v, sym)}{'' if sym else ' ' + unit}".replace("  ", " "))
        queries.append(dict(q=f"What is the current {qname} {attr}? Give the value in force today.",
                            gt=fmt(v, sym), category=cat))
    # decoys: unrelated items with confusingly-similar names + values (punish string-matching)
    pool = list(DECOYS); rng.shuffle(pool); di = 0
    target = n_distractors + 4 * (n_rename + n_norename)
    while len(memos) < target:
        name = pool[di % len(pool)]; di += 1
        add(rng.choice([2019, 2020, 2021, 2022, 2023]), rng.randint(1, 12), rng.randint(1, 28),
            f"The {name} costs £{rng.choice([1,2,5,10,15])} per month.")
    memos.sort(key=lambda x: x[0])
    prose = ("PRODUCT POLICY LOG (chronological; full history, nothing removed).\n\n"
             + "\n".join(f"[{d[0]:04d}-{d[1]:02d}-{d[2]:02d}] {t}" for d, t in memos) + "\n")
    spec = ("CURRENT PRODUCT SPECIFICATION (authoritative; current names and values).\n\n"
            + "\n".join(sorted(set(spec_lines))) + "\n")
    return prose, spec, queries


def save(rec):
    with open(RESULTS, "a") as f:
        f.write(json.dumps(rec) + "\n")

def run_cell(ratio, seed, arm, model, n_rename, n_norename, n_distractors):
    prose, spec, queries = generate_term(seed, n_rename, n_norename, n_distractors, ratio)
    ctx = prose if arm == "prose" else spec
    recs = []
    for qd in queries:
        a = ask(ctx, qd["q"], model)
        recs.append(dict(silent_fraction=ratio, seed=seed, arm=arm, model=model,
                         category=qd["category"], gt=qd["gt"], answer=a, correct=matches(a, qd["gt"])))
    return recs

def main():
    open(RESULTS, "w").close()
    FRACS = [0.0, 0.5, 1.0]
    SEEDS = list(range(200, 206))
    NR, NN, ND = 6, 2, 40
    tasks = [("prose", "opus", f, s) for f in FRACS for s in SEEDS]
    tasks += [("spec", "opus", f, s) for f in [0.0, 1.0] for s in SEEDS[:3]]
    done = 0
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(run_cell, f, s, arm, model, NR, NN, ND): (arm, model, f, s)
                for (arm, model, f, s) in tasks}
        for fut in cf.as_completed(futs):
            arm, model, f, s = futs[fut]
            try:
                for rec in fut.result(): save(rec)
            except Exception as e:
                save(dict(silent_fraction=f, seed=s, arm=arm, error=str(e)))
            done += 1
            print(f"[{done}/{len(tasks)}] {arm}/{model} silent_frac={f} seed={s}", flush=True)
    print("DONE")

if __name__ == "__main__":
    main()
