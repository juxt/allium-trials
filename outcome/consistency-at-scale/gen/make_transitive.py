"""Generate a requirements corpus whose contradiction is TRANSITIVE and camouflaged: policy
constants linked by cross-references (A equals B, B equals C, ...) plus anchors (D is 2000). One
chain closes inconsistently (its transitive value conflicts with a direct assignment); many decoy
chains are consistent. The conflict exists only as a multi-hop chain scattered through the doc, so
it cannot be seen by reading a pair — you must build the equality graph. A solver does this
trivially. Requirements are shuffled so chains are non-contiguous.

Usage: python3 make_transitive.py <N> <seed> <out_prose.md> <out_spec.allium>
"""
import sys

# deterministic PRNG (no Math.random / os.urandom): a linear congruential generator
class LCG:
    def __init__(self, seed): self.s = seed & 0xffffffff
    def nxt(self): self.s = (1103515245 * self.s + 12345) & 0x7fffffff; return self.s
    def rand(self, n): return self.nxt() % n
    def shuffle(self, xs):
        for i in range(len(xs) - 1, 0, -1):
            j = self.rand(i + 1); xs[i], xs[j] = xs[j], xs[i]
        return xs

METRICS = ["apr_cap_bps", "fee_cap", "penalty_bps", "reserve_pct", "grace_days", "max_ltv_pct",
           "min_amount", "max_amount", "min_term", "max_term"]
PRODUCTS = ["personal", "auto", "mortgage", "business", "student", "card", "overdraft",
            "bridging", "asset", "invoice", "green", "premium", "starter", "flex", "pro"]


def var_name(i):
    return f"{METRICS[i % len(METRICS)]}_{PRODUCTS[(i // len(METRICS)) % len(PRODUCTS)]}_{i}"


def prose_of_var(nm):
    metric, product, idx = nm.rsplit("_", 2)
    human = {"apr_cap_bps": "APR cap", "fee_cap": "fee cap", "penalty_bps": "late penalty",
             "reserve_pct": "capital reserve", "grace_days": "grace period", "max_ltv_pct": "maximum LTV",
             "min_amount": "minimum advance", "max_amount": "maximum advance", "min_term": "minimum term",
             "max_term": "maximum term"}.get(metric, metric)
    # Include the disambiguator so each prose name is 1:1 with its Allium variable (no spurious
    # collisions when (metric, product) repeats across the corpus).
    return f"the {product} {human} (schedule {idx})"


def main():
    N = int(sys.argv[1]); seed = int(sys.argv[2]); out_prose = sys.argv[3]; out_spec = sys.argv[4]
    rng = LCG(seed)
    # Build chains until we have ~N requirements. Each chain: 1 anchor + (len-1) links = len reqs.
    reqs = []          # each: ("anchor", var, value) or ("link", var, other)
    vid = 0
    chain_id = 0
    conflict_placed = False
    conflict_note = ""
    while len(reqs) < N - 1:
        clen = 4 + rng.rand(5)                       # chain length 4..8
        anchor_val = 100 + rng.rand(900)
        vars_in_chain = [vid + k for k in range(clen)]
        vid += clen
        # links: v[k] = v[k-1]
        chain_reqs = [("anchor", vars_in_chain[0], anchor_val)]
        for k in range(1, clen):
            chain_reqs.append(("link", vars_in_chain[k], vars_in_chain[k - 1]))
        # make exactly ONE chain transitively contradictory: add a direct anchor on the LAST var
        # with a different value, so chain says v_last = anchor_val but a stray req says v_last = other.
        if not conflict_placed and len(reqs) > N // 3:
            other = anchor_val + 500
            chain_reqs.append(("anchor", vars_in_chain[-1], other))
            conflict_placed = True
            conflict_note = f"chain of {clen} links from {var_name(vars_in_chain[0])} forces it to {anchor_val}, but a direct requirement sets it to {other}"
        reqs.extend(chain_reqs)
        chain_id += 1
    reqs = reqs[:N]
    rng.shuffle(reqs)

    # ---- prose ----
    lines = ["# Lending policy — cross-referenced requirements\n",
             "Numbered requirements. Many reference each other (\"X equals Y\"); some set a value.\n"]
    for idx, r in enumerate(reqs, 1):
        if r[0] == "anchor":
            lines.append(f"{idx}. {prose_of_var(var_name(r[1]))[0].upper()}{prose_of_var(var_name(r[1]))[1:]} is {r[2]}.\n")
        else:
            lines.append(f"{idx}. {prose_of_var(var_name(r[1]))[0].upper()}{prose_of_var(var_name(r[1]))[1:]} equals {prose_of_var(var_name(r[2]))}.\n")
    open(out_prose, "w").write("".join(lines))

    # ---- allium ----
    used = {}
    for r in reqs:
        used[r[1]] = True
        if r[0] == "link":
            used[r[2]] = True
    obs = [f"  observable state {var_name(v)} : Nat" for v in sorted(used)]
    invs = []
    for idx, r in enumerate(reqs, 1):
        if r[0] == "anchor":
            invs.append(f"  invariant q{idx:04d} means {var_name(r[1])} = {r[2]}")
        else:
            invs.append(f"  invariant q{idx:04d} means {var_name(r[1])} = {var_name(r[2])}")
    spec = ["-- allium: 4", "component LendingPolicy"] + obs + invs + ["end", ""]
    open(out_spec, "w").write("\n".join(spec))
    print(f"N={N} seed={seed}: {len(reqs)} reqs, {len(used)} vars. Conflict: {conflict_note}")


if __name__ == "__main__":
    main()
