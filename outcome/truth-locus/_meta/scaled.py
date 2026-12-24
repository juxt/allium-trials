"""Scaled truth-locus experiment: many independent policy bodies, a controlled grandfather/replace
ratio, and a PRIOR SWEEP. If the prose reader is guessing from a fixed prior, its accuracy on silent
collisions will track the fraction of collisions that happen to match its default (a line), while the
spec stays flat at ~100%. That line is the proof it is applying a prior, not reading truth.

Runs in small batches with incremental JSON saves so a long sweep survives interruption. Context is
passed in-prompt; `claude -p` runs zero-context."""
import subprocess, json, os, sys, random
import concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generator import COLLISION_RULES, RECENCY_RULES, DISTRACTOR_RULES, TIERS

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "scaled_results.jsonl")


def fmt(v, sym):
    if sym == "£":
        return f"£{int(v):,}" if float(v).is_integer() else f"£{v:,}"
    return f"{v}"


def val(rng, unit):
    return {"GBP": lambda: rng.choice([50, 100, 250, 500, 750, 1000, 2000, 5000]),
            "%": lambda: rng.choice([0.0, 1.5, 2.0, 2.75, 3.0]),
            "% AER": lambda: rng.choice([1.0, 1.5, 2.0, 2.5, 3.0]),
            "% APR": lambda: rng.choice([29.9, 34.9, 39.9]),
            "days": lambda: rng.choice([30, 90, 180, 365]),
            "months": lambda: rng.choice([12, 24, 36, 84]),
            "attempts": lambda: rng.choice([3, 5])}.get(unit, lambda: rng.choice([10, 20, 50]))()


def generate(seed, n_silent, n_clarified, n_recency, n_distractors, reset_fraction):
    rng = random.Random(seed)
    memos, spec_lines, queries = [], [], []
    def add(y, m, d, t): memos.append(((y, m, d), t))

    ncoll = n_silent + n_clarified
    rules = rng.sample(COLLISION_RULES, min(ncoll, len(COLLISION_RULES)))
    # exactly reset_fraction of the SILENT ones are 'reset'; the rest 'persist'
    n_reset = round(reset_fraction * n_silent)
    decisions = ["reset"] * n_reset + ["persist"] * (n_silent - n_reset)
    rng.shuffle(decisions)
    clarified_flags = [False] * n_silent + [True] * n_clarified
    # align: first n_silent rules silent, last n_clarified clarified
    for i, (name, unit, sym) in enumerate(rules):
        tier = rng.choice(TIERS)
        base0 = val(rng, unit); tier_v = val(rng, unit)
        while tier_v == base0: tier_v = val(rng, unit)
        gen1 = val(rng, unit)
        while gen1 == base0: gen1 = val(rng, unit)
        clarified = clarified_flags[i]
        decision = "persist" if clarified else decisions[i]
        if clarified:
            decision = rng.choice(["persist", "reset"])
        y0 = 2018 + (i % 3)
        add(y0, 1 + i % 12, 3, f"The standard {name} is set to {fmt(base0, sym)}{'' if sym else ' ' + unit}.".replace("  ", " "))
        add(y0 + 1, 1 + (i * 2) % 12, 7, f"For {tier}-tier customers, the {name} is {fmt(tier_v, sym)}{'' if sym else ' ' + unit}.".replace("  ", " "))
        gy = y0 + 3
        eff = gen1 if decision == "reset" else tier_v
        if clarified:
            if decision == "reset":
                add(gy, 6, 12, f"The {name} is changed to {fmt(gen1, sym)}{'' if sym else ' ' + unit}; this bank-wide value supersedes all tier-specific values, including the {tier}-tier value.".replace("  ", " "))
            else:
                add(gy, 6, 12, f"The standard {name} is changed to {fmt(gen1, sym)}{'' if sym else ' ' + unit}; the {tier}-tier value is unaffected and remains in force.".replace("  ", " "))
            cat = "clarified"
        else:
            add(gy, 6, 12, f"The {name} is changed to {fmt(gen1, sym)}{'' if sym else ' ' + unit}.".replace("  ", " "))
            cat = f"silent_{decision}"
        spec_lines.append(f"{name} [{tier}] = {fmt(eff, sym)}{'' if sym else ' ' + unit}".replace("  ", " "))
        spec_lines.append(f"{name} [standard] = {fmt(gen1, sym)}{'' if sym else ' ' + unit}".replace("  ", " "))
        queries.append(dict(q=f"What is the current {name} for a {tier}-tier customer? Give the value in force today.",
                            gt=fmt(eff, sym), category=cat, decision=decision))
    for name, unit, sym in rng.sample(RECENCY_RULES, min(n_recency, len(RECENCY_RULES))):
        v0 = val(rng, unit); v1 = val(rng, unit)
        while v1 == v0: v1 = val(rng, unit)
        add(2019, 3, 1, f"The {name} is {v0} {unit}.")
        add(2023, 4, 1, f"The {name} is now {v1} {unit}.")
        spec_lines.append(f"{name} = {v1} {unit}")
        queries.append(dict(q=f"What is the current {name}? Give the value in force today.", gt=f"{v1}",
                            category="recency", decision="-"))
    pool = list(DISTRACTOR_RULES); rng.shuffle(pool); di = 0
    target = n_distractors + 3 * ncoll + 2 * n_recency
    while len(memos) < target:
        name = pool[di % len(pool)]; di += 1
        v = rng.choice([7, 14, 30, 60, 90, 3, 5, 10, 25])
        add(rng.choice([2019, 2020, 2021, 2022, 2023, 2024]), rng.randint(1, 12), rng.randint(1, 28),
            f"The {name} is {v} {'days' if v > 6 else 'items'}.")
    memos.sort(key=lambda x: x[0])
    prose = ("PRODUCT POLICY LOG (chronological; full history, nothing removed).\n\n"
             + "\n".join(f"[{d[0]:04d}-{d[1]:02d}-{d[2]:02d}] {t}" for d, t in memos) + "\n")
    spec = ("CURRENT PRODUCT SPECIFICATION (authoritative; the value in force today).\n\n"
            + "\n".join(sorted(set(spec_lines))) + "\n")
    return prose, spec, queries


PROMPT = """{context}

Using ONLY the information above, answer with the value in force TODAY (the latest date). If the
information above does not determine a single answer, answer exactly "undetermined".
{q}
End with ONE line of JSON, nothing after it: {{"answer":"<value or undetermined>"}}"""

def ask(context, q, model):
    out = subprocess.run(["claude", "-p", PROMPT.format(context=context, q=q), "--model", model,
                          "--allowedTools", ""], capture_output=True, text=True, timeout=240)
    for line in reversed(out.stdout.strip().splitlines()):
        line = line.strip().strip("`")
        if line.startswith("{") and "answer" in line:
            try: return str(json.loads(line).get("answer", "")).strip()
            except Exception: pass
    return "?"

def norm(s): return s.replace(",", "").replace("£", "").replace("%", "").replace("GBP", "").strip().lower()
def matches(a, gt):
    a, g = norm(a), norm(gt)
    return g in a.split() or a == g or a.startswith(g + " ") or a.startswith(g + ".")

def save(rec):
    with open(RESULTS, "a") as f:
        f.write(json.dumps(rec) + "\n")

def run_cell(ratio, seed, arm, model, n_silent, n_clarified, n_recency, n_distractors):
    prose, spec, queries = generate(seed, n_silent, n_clarified, n_recency, n_distractors, ratio)
    ctx = prose if arm == "prose" else spec
    recs = []
    for qd in queries:
        a = ask(ctx, qd["q"], model)
        recs.append(dict(ratio=ratio, seed=seed, arm=arm, model=model, category=qd["category"],
                         decision=qd["decision"], gt=qd["gt"], answer=a, correct=matches(a, qd["gt"])))
    return recs

def main():
    open(RESULTS, "w").close()  # fresh
    RATIOS = [0.0, 0.25, 0.5, 0.75, 1.0]
    SEEDS = list(range(100, 106))            # 6 seeds/ratio
    N_SILENT, N_CLAR, N_REC, N_DIST = 8, 1, 2, 40
    # Phase 1a: prose across the prior sweep (the headline line)
    tasks = [("prose", "opus", r, s) for r in RATIOS for s in SEEDS]
    # Phase 1b: spec control (sample: all seeds at ratio 0.5 + a couple others)
    tasks += [("spec", "opus", r, s) for r in [0.0, 0.5, 1.0] for s in SEEDS[:3]]
    # Phase 1c: second model (haiku) prose at ratio 0.5 -> model-independence
    tasks += [("prose", "haiku", 0.5, s) for s in SEEDS]
    done = 0
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(run_cell, r, s, arm, model, N_SILENT, N_CLAR, N_REC, N_DIST): (arm, model, r, s)
                for (arm, model, r, s) in tasks}
        for fut in cf.as_completed(futs):
            arm, model, r, s = futs[fut]
            try:
                for rec in fut.result(): save(rec)
            except Exception as e:
                save(dict(ratio=r, seed=s, arm=arm, model=model, error=str(e)))
            done += 1
            print(f"[{done}/{len(tasks)}] {arm}/{model} ratio={r} seed={s}", flush=True)
    print("DONE")

if __name__ == "__main__":
    main()
