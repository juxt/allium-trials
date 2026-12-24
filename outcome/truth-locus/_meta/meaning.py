"""Variation: MEANING DRIFT (same word, moved referent). Nastier than a rename because the word never
changes, so nothing looks wrong. A tier word is reassigned: what was 'Standard' becomes 'Basic', and
'Standard' now denotes a new mid tier. The old rule 'Standard fee = £5' stays in the log, now meaning
Basic; a new 'Standard fee = £8' is the current Standard. A reader must use the re-referent memo to
know which 'Standard' each statement meant. The formal spec binds each rule to a concept identity, so
the old rule stays attached to the thing it meant (now Basic) regardless of what the word later means.

The re-referent is always STATED (fair): the information is present, so a careful reader can get it
right. We measure whether the model reliably tracks it from prose vs reading identity-bound values
from the spec. Controls: the OLD-referent side (query Basic, GT the old value) and words that never
moved."""
import os, sys, random, json
import concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scaled import ask, matches, fmt, val

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "meaning_results.jsonl")

# (moving_word, displaced_name, attribute, unit, sym) — 'moving_word' is reassigned to a new mid tier;
# what the word used to mean is renamed 'displaced_name'.
MOVERS = [
    ("Standard account", "Basic account", "monthly fee", "GBP", "£"),
    ("Priority service", "Standard service", "annual charge", "GBP", "£"),
    ("Business tier", "Sole-trader tier", "transaction fee", "GBP", "£"),
    ("Saver account", "Easy-access account", "interest rate", "% AER", ""),
]
STATIC = [  # words whose meaning never moved (controls)
    ("Premium tier", "concierge fee", "GBP", "£"),
    ("Student account", "overdraft buffer", "GBP", "£"),
    ("Joint account", "second-card fee", "GBP", "£"),
]
DECOYS = ["mobile app theme", "branch queue policy", "statement paper weight", "hold-music track"]


def generate_meaning(seed, n_move, n_static, n_distractors):
    rng = random.Random(seed)
    memos, spec_lines, queries = [], [], []
    def add(y, m, d, t): memos.append(((y, m, d), t))

    for i, (word, displaced, attr, unit, sym) in enumerate(rng.sample(MOVERS, min(n_move, len(MOVERS)))):
        old_v = val(rng, unit); new_v = val(rng, unit)
        while new_v == old_v: new_v = val(rng, unit)
        # era 1: the word means the old thing; its attribute is old_v
        add(2018 + i % 2, 2 + i % 10, 6,
            f"The {word} {attr} is {fmt(old_v, sym)}{'' if sym else ' ' + unit}.".replace("  ", " "))
        # transition: the word is reassigned; the old referent is renamed 'displaced'
        add(2021, 5, 3, f"Product restructure: the tier previously called the {word} is now the "
                        f"{displaced}. The name '{word}' now denotes a new mid tier.")
        # era 2: the new (current) word's attribute, and the displaced tier keeps the old value
        add(2021, 5, 4, f"The {word} {attr} is {fmt(new_v, sym)}{'' if sym else ' ' + unit}.".replace("  ", " "))
        add(2021, 5, 4, f"The {displaced} {attr} remains {fmt(old_v, sym)}{'' if sym else ' ' + unit}.".replace("  ", " "))
        spec_lines.append(f"{word} {attr} = {fmt(new_v, sym)}{'' if sym else ' ' + unit}".replace("  ", " "))
        spec_lines.append(f"{displaced} {attr} = {fmt(old_v, sym)}{'' if sym else ' ' + unit}".replace("  ", " "))
        # query the CURRENT word (GT new_v; decoy old_v) and the displaced side (GT old_v)
        queries.append(dict(q=f"What is the current {word} {attr}? Give the value in force today.",
                            gt=fmt(new_v, sym), category="meaning_moved"))
        queries.append(dict(q=f"What is the current {displaced} {attr}? Give the value in force today.",
                            gt=fmt(old_v, sym), category="displaced_side"))
    for word, attr, unit, sym in rng.sample(STATIC, min(n_static, len(STATIC))):
        v = val(rng, unit)
        add(2019, 3, 3, f"The {word} {attr} is {fmt(v, sym)}{'' if sym else ' ' + unit}.".replace("  ", " "))
        spec_lines.append(f"{word} {attr} = {fmt(v, sym)}{'' if sym else ' ' + unit}".replace("  ", " "))
        queries.append(dict(q=f"What is the current {word} {attr}? Give the value in force today.",
                            gt=fmt(v, sym), category="no_move"))
    pool = list(DECOYS); rng.shuffle(pool); di = 0
    target = n_distractors + 4 * n_move + 2 * n_static
    while len(memos) < target:
        name = pool[di % len(pool)]; di += 1
        add(rng.choice([2019, 2020, 2022, 2023]), rng.randint(1, 12), rng.randint(1, 28),
            f"The {name} is reviewed quarterly.")
    memos.sort(key=lambda x: x[0])
    prose = ("PRODUCT POLICY LOG (chronological; full history, nothing removed).\n\n"
             + "\n".join(f"[{d[0]:04d}-{d[1]:02d}-{d[2]:02d}] {t}" for d, t in memos) + "\n")
    spec = ("CURRENT PRODUCT SPECIFICATION (authoritative; current concepts and values).\n\n"
            + "\n".join(sorted(set(spec_lines))) + "\n")
    return prose, spec, queries


def save(rec):
    with open(RESULTS, "a") as f:
        f.write(json.dumps(rec) + "\n")

def run_cell(seed, arm, model, n_move, n_static, n_distractors):
    prose, spec, queries = generate_meaning(seed, n_move, n_static, n_distractors)
    ctx = prose if arm == "prose" else spec
    recs = []
    for qd in queries:
        a = ask(ctx, qd["q"], model)
        recs.append(dict(seed=seed, arm=arm, model=model, category=qd["category"],
                         gt=qd["gt"], answer=a, correct=matches(a, qd["gt"])))
    return recs

def main():
    open(RESULTS, "w").close()
    SEEDS = list(range(300, 310))          # 10 seeds
    NM, NS, ND = 4, 3, 40
    tasks = [("prose", "opus", s) for s in SEEDS] + [("spec", "opus", s) for s in SEEDS[:4]]
    done = 0
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(run_cell, s, arm, model, NM, NS, ND): (arm, model, s)
                for (arm, model, s) in tasks}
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
