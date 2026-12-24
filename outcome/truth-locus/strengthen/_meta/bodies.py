"""Shared policy bodies for the two Benefit-4 strengthening tests. Reuses the truth-locus generator's
rule set and helpers, but renders the SAME underlying policy three ways and exposes structured facts.

  spec           : resolved current state, one field per (rule, tier).
  prose_appended : the dated, append-only log (nothing removed) — the accreting form.
  prose_current  : a well-maintained current-state prose doc, one paragraph per rule with tiers
                   colocated, stating only the values in force today (no history).

The `facts` list gives, per collision rule, the (rule, tier, current tier value, current standard
value, category, decision) so both drivers can build an oracle and queries. Silent collisions are the
cases whose resolution the appended log never records.
"""
import os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_meta"))
from scaled import fmt, val, COLLISION_RULES, RECENCY_RULES, TIERS  # reuse the exact rule set/helpers


def build(seed, n_silent=6, n_clarified=1, n_recency=2, n_distractors=30, reset_fraction=0.5):
    rng = random.Random(seed)
    memos = []            # (date, text) for the appended log
    def add(y, m, d, t): memos.append(((y, m, d), t))
    spec_lines, current_paras, facts, queries = [], [], [], []

    ncoll = n_silent + n_clarified
    rules = rng.sample(COLLISION_RULES, min(ncoll, len(COLLISION_RULES)))
    n_reset = round(reset_fraction * n_silent)
    decisions = ["reset"] * n_reset + ["persist"] * (n_silent - n_reset)
    rng.shuffle(decisions)
    clarified_flags = [False] * n_silent + [True] * n_clarified

    for i, (name, unit, sym) in enumerate(rules):
        tier = rng.choice(TIERS)
        base0 = val(rng, unit); tier_v = val(rng, unit)
        while tier_v == base0: tier_v = val(rng, unit)
        gen1 = val(rng, unit)
        while gen1 == base0: gen1 = val(rng, unit)
        clarified = clarified_flags[i]
        decision = rng.choice(["persist", "reset"]) if clarified else decisions[i]
        eff = gen1 if decision == "reset" else tier_v
        y0 = 2018 + (i % 3); gy = y0 + 3
        u = "" if sym else " " + unit
        # appended log: original standard, then tier exception, then a later general change
        add(y0, 1 + i % 12, 3, f"The standard {name} is set to {fmt(base0, sym)}{u}.".replace("  ", " "))
        add(y0 + 1, 1 + (i * 2) % 12, 7, f"For {tier}-tier customers, the {name} is {fmt(tier_v, sym)}{u}.".replace("  ", " "))
        if clarified:
            if decision == "reset":
                add(gy, 6, 12, f"The {name} is changed to {fmt(gen1, sym)}{u}; this bank-wide value supersedes all tier-specific values, including the {tier}-tier value.".replace("  ", " "))
            else:
                add(gy, 6, 12, f"The standard {name} is changed to {fmt(gen1, sym)}{u}; the {tier}-tier value is unaffected and remains in force.".replace("  ", " "))
            cat = "clarified"
        else:
            add(gy, 6, 12, f"The {name} is changed to {fmt(gen1, sym)}{u}.".replace("  ", " "))
            cat = f"silent_{decision}"
        # resolved spec
        spec_lines.append(f"{name} [{tier}] = {fmt(eff, sym)}{u}".replace("  ", " "))
        spec_lines.append(f"{name} [standard] = {fmt(gen1, sym)}{u}".replace("  ", " "))
        # current-state prose (colocated, resolved, no history)
        current_paras.append(f"{name}: the standard value is {fmt(gen1, sym)}{u}; for {tier}-tier customers it is {fmt(eff, sym)}{u}.".replace("  ", " "))
        facts.append(dict(rule=name, tier=tier, tier_value=fmt(eff, sym), standard_value=fmt(gen1, sym),
                          unit=unit, sym=sym, category=cat, decision=decision))
        queries.append(dict(rule=name, tier=tier, q=f"What is the current {name} for a {tier}-tier customer? Give the value in force today.",
                            gt=fmt(eff, sym), category=cat))

    # recency rules (latest-wins, no tiers)
    for name, unit, sym in rng.sample(RECENCY_RULES, min(n_recency, len(RECENCY_RULES))):
        v0 = val(rng, unit); v1 = val(rng, unit)
        while v1 == v0: v1 = val(rng, unit)
        u = "" if sym else " " + unit
        add(2019, 3, 1, f"The {name} is {fmt(v0, sym)}{u}.".replace("  ", " "))
        add(2023, 4, 1, f"The {name} is now {fmt(v1, sym)}{u}.".replace("  ", " "))
        spec_lines.append(f"{name} [standard] = {fmt(v1, sym)}{u}".replace("  ", " "))
        current_paras.append(f"{name}: {fmt(v1, sym)}{u}.".replace("  ", " "))
        facts.append(dict(rule=name, tier="standard", tier_value=fmt(v1, sym), standard_value=fmt(v1, sym),
                          unit=unit, sym=sym, category="recency", decision="-"))
        queries.append(dict(rule=name, tier="standard", q=f"What is the current {name}? Give the value in force today.",
                            gt=fmt(v1, sym), category="recency"))

    # distractors pad the appended log and current doc equally
    from scaled import DISTRACTOR_RULES
    pool = list(DISTRACTOR_RULES); rng.shuffle(pool); di = 0
    while len(memos) < n_distractors + 3 * ncoll + 2 * n_recency:
        nm = pool[di % len(pool)]; di += 1
        v = rng.choice([7, 14, 30, 60, 90])
        add(rng.choice([2019, 2020, 2021, 2022, 2023]), rng.randint(1, 12), rng.randint(1, 28), f"The {nm} is {v} days.")

    memos.sort(key=lambda x: x[0])
    prose_appended = ("PRODUCT POLICY LOG (chronological; full history, nothing removed).\n\n"
                      + "\n".join(f"[{d[0]:04d}-{d[1]:02d}-{d[2]:02d}] {t}" for d, t in memos) + "\n")
    spec = ("CURRENT PRODUCT SPECIFICATION (authoritative; the value in force today).\n\n"
            + "\n".join(sorted(set(spec_lines))) + "\n")
    prose_current = ("CURRENT PRODUCT POLICY (the values in force today; maintained in place).\n\n"
                     + "\n".join(sorted(set(current_paras))) + "\n")
    return dict(spec=spec, prose_appended=prose_appended, prose_current=prose_current,
                facts=facts, queries=queries)


if __name__ == "__main__":
    b = build(seed=1)
    from collections import Counter
    print("facts:", len(b["facts"]), "categories:", dict(Counter(f["category"] for f in b["facts"])))
    print("\n--- prose_current (excerpt) ---"); print("\n".join(b["prose_current"].splitlines()[:6]))
    print("\n--- spec (excerpt) ---"); print("\n".join(b["spec"].splitlines()[:6]))
    sil = [f for f in b["facts"] if f["category"].startswith("silent")]
    print("\nsilent-collision facts (rule, tier, current value):")
    for f in sil: print(f"  {f['rule']} [{f['tier']}] = {f['tier_value']}  ({f['category']})")
