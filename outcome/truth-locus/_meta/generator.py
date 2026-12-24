"""'A place for meaning' generator. Produces an evolving banking-policy body in two media:

  PROSE  -- append-only dated memos (nothing deleted), as a real knowledge base accretes.
  SPEC   -- the resolved current state, one value per rule x tier (what in-place editing yields).

The engineered hazard is the SILENT scoped-then-general collision: a tier exception set early, then a
later GENERAL change that does not mention the tier. Whether the exception survives is a business
DECISION that can go either way; the SPEC records it (editing forced it), the PROSE is silent. Ground
truth per collision is split (persist/reset) by seed, so no single default a reader adopts can be
right on all of them. Fairness controls: CLARIFIED collisions (the prose DOES state the cross-effect)
and RECENCY rules (plain latest-wins). Distractors pad the body to a target size (the scale knob).

Deterministic given a seed. Query set is constant across sizes; only the distractor volume grows, so
any accuracy change with size is the body size talking, not the query set."""
import random

TIERS = ["premium", "student", "business"]

# (rule_name, unit, phrasing) for tiered collision rules
COLLISION_RULES = [
    ("daily ATM withdrawal limit", "GBP", "£"),
    ("savings interest rate", "% AER", ""),
    ("monthly account fee", "GBP", "£"),
    ("foreign transaction fee", "%", ""),
    ("overdraft interest rate", "% APR", ""),
    ("wire transfer fee", "GBP", "£"),
    ("card replacement fee", "GBP", "£"),
    ("early closure charge", "GBP", "£"),
    ("standing order limit", "GBP", "£"),
    ("cash deposit daily limit", "GBP", "£"),
]

RECENCY_RULES = [
    ("account dormancy period", "days", ""),
    ("statement retention period", "months", ""),
    ("chargeback response window", "days", ""),
    ("PIN retry limit", "attempts", ""),
]

DISTRACTOR_RULES = [
    "branch counter opening hours", "mobile app session timeout", "paper statement charge",
    "joint-account signatory rule", "direct debit indemnity window", "cheque clearing cycle",
    "ATM daily balance-enquiry cap", "notice period for account switching", "beneficiary cooling-off",
    "duplicate statement charge", "travel notification window", "overseas ATM daily count",
    "cardless withdrawal cap", "faster-payment inbound cap", "goodwill gesture ceiling",
]


def _date(y, m, d):
    return f"{y:04d}-{m:02d}-{d:02d}"


class Gen:
    def __init__(self, seed, n_collisions, n_distractors, clarified_every=4):
        self.rng = random.Random(seed)
        self.n_collisions = n_collisions
        self.n_distractors = n_distractors
        self.clarified_every = clarified_every

    def val(self, unit):
        if unit == "GBP": return self.rng.choice([50, 100, 250, 500, 750, 1000, 2000, 5000])
        if unit == "%": return round(self.rng.choice([0.0, 1.5, 2.0, 2.75, 3.0]), 2)
        if unit == "% AER": return round(self.rng.choice([1.0, 1.5, 2.0, 2.5, 3.0]), 2)
        if unit == "% APR": return round(self.rng.choice([29.9, 34.9, 39.9]), 1)
        if unit == "days": return self.rng.choice([30, 90, 180, 365])
        if unit == "months": return self.rng.choice([12, 24, 36, 84])
        if unit == "attempts": return self.rng.choice([3, 5])
        return self.rng.choice([10, 20, 50])

    def fmt(self, v, sym):
        if sym == "£":
            return f"£{int(v):,}" if float(v).is_integer() else f"£{v:,}"
        return f"{v}"

    def build(self):
        memos = []   # (date_tuple, text)
        spec_lines = []
        queries = []  # (question, ground_truth_str, category)
        yr = 2018

        def add(y, m, d, text): memos.append(((y, m, d), text))

        # --- collision rules ---
        rules = self.rng.sample(COLLISION_RULES, min(self.n_collisions, len(COLLISION_RULES)))
        for i, (name, unit, sym) in enumerate(rules):
            tier = self.rng.choice(TIERS)
            base0 = self.val(unit)
            tier_v = self.val(unit)
            while tier_v == base0: tier_v = self.val(unit)
            gen1 = self.val(unit)
            while gen1 == base0: gen1 = self.val(unit)
            decision = self.rng.choice(["persist", "reset"])
            clarified = (i % self.clarified_every == self.clarified_every - 1)
            y0 = 2018 + (i % 3)
            add(y0, 1 + i % 12, 3, f"The standard {name} is set to {self.fmt(base0, sym)}{'' if sym else ' ' + unit}.".replace("  ", " "))
            add(y0 + 1, 1 + (i * 2) % 12, 7, f"For {tier}-tier customers, the {name} is {self.fmt(tier_v, sym)}{'' if sym else ' ' + unit}.".replace("  ", " "))
            # later GENERAL change
            gy = y0 + 3
            if clarified:
                eff = gen1 if decision == "reset" else tier_v
                if decision == "reset":
                    add(gy, 6, 12, f"The {name} is changed to {self.fmt(gen1, sym)}{'' if sym else ' ' + unit}; this bank-wide value supersedes all tier-specific values, including the {tier}-tier value.".replace("  ", " "))
                else:
                    add(gy, 6, 12, f"The standard {name} is changed to {self.fmt(gen1, sym)}{'' if sym else ' ' + unit}; the existing {tier}-tier value is unaffected and remains in force.".replace("  ", " "))
                cat = "clarified"
            else:
                # SILENT: general change does not mention the tier at all
                add(gy, 6, 12, f"The {name} is changed to {self.fmt(gen1, sym)}{'' if sym else ' ' + unit}.".replace("  ", " "))
                eff = gen1 if decision == "reset" else tier_v
                cat = f"silent_{decision}"
            spec_lines.append(f"{name} [{tier}] = {self.fmt(eff, sym)}{'' if sym else ' ' + unit}".replace("  ", " "))
            spec_lines.append(f"{name} [standard] = {self.fmt(gen1, sym)}{'' if sym else ' ' + unit}".replace("  ", " "))
            queries.append((f"What is the current {name} for a {tier}-tier customer? Give the value in force today.",
                            self.fmt(eff, sym), cat))

        # --- recency rules (no tiers, latest wins, 1-2 changes) ---
        for name, unit, sym in self.rng.sample(RECENCY_RULES, min(4, len(RECENCY_RULES))):
            v0 = self.val(unit); v1 = self.val(unit)
            while v1 == v0: v1 = self.val(unit)
            add(2019, 3, 1, f"The {name} is {v0} {unit}.")
            add(2023, 4, 1, f"The {name} is now {v1} {unit}.")
            spec_lines.append(f"{name} = {v1} {unit}")
            queries.append((f"What is the current {name}? Give the value in force today.", f"{v1}", "recency"))

        # --- distractors (never queried) to pad the body to size ---
        pool = list(DISTRACTOR_RULES)
        self.rng.shuffle(pool)
        di = 0
        while len([m for m in memos]) < self.n_distractors + 3 * self.n_collisions + 8:
            name = pool[di % len(pool)]; di += 1
            v = self.rng.choice([7, 14, 30, 60, 90, 3, 5, 10, 25])
            y = self.rng.choice([2019, 2020, 2021, 2022, 2023, 2024])
            add(y, self.rng.randint(1, 12), self.rng.randint(1, 28),
                f"The {name} is {v} {'days' if v > 6 else 'items'}.")
            if self.rng.random() < 0.4:
                add(y + 1, self.rng.randint(1, 12), self.rng.randint(1, 28),
                    f"Clarification: the {name} is measured from the transaction posting date.")

        memos.sort(key=lambda x: x[0])
        prose = ("PRODUCT POLICY LOG (chronological; full history, nothing removed).\n\n"
                 + "\n".join(f"[{_date(*d)}] {t}" for d, t in memos) + "\n")
        spec = ("CURRENT PRODUCT SPECIFICATION (authoritative; the value in force today).\n\n"
                + "\n".join(sorted(set(spec_lines))) + "\n")
        return prose, spec, queries, len(memos)


if __name__ == "__main__":
    g = Gen(seed=7, n_collisions=8, n_distractors=40)
    prose, spec, queries, nmemos = g.build()
    print(f"memos={nmemos}  prose_chars={len(prose)}  queries={len(queries)}")
    from collections import Counter
    print("query categories:", Counter(c for _, _, c in queries))
    print("\n--- SPEC (excerpt) ---"); print("\n".join(spec.splitlines()[:8]))
    print("\n--- a few queries + GT ---")
    for q, gt, c in queries[:6]:
        print(f"  [{c}] {gt:>8}  {q[:70]}")
