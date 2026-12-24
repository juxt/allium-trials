"""Generate a requirements corpus of size N in two media (prose + Allium), with ONE semantically
buried contradiction: two requirements that both define the outstanding-balance floor, to
conflicting values (0 and -100). Worded differently in prose so it is not a keyword match; the
same observable in Allium so the checker's joint-satisfiability sees it.

Usage: python3 make_corpus.py <N> <out_prose.md> <out_spec.allium>
"""
import sys

# Benign policy constants: (allium_name, type, value, prose_sentence). Each is a DISTINCT concept,
# so the whole set is mutually consistent. Parametric families give us plenty to reach N=200.
PRODUCTS = ["personal", "mortgage", "auto", "business", "student", "credit_card", "overdraft",
            "bridging", "asset_finance", "invoice_finance"]
METRICS = [
    ("apr_cap_bps", "Nat", "the maximum APR for a {p} loan is {v} basis points"),
    ("orig_fee_cap", "Money", "the origination fee for a {p} loan may not exceed {v} pence"),
    ("min_term_months", "Nat", "the minimum term for a {p} loan is {v} months"),
    ("max_term_months", "Nat", "the maximum term for a {p} loan is {v} months"),
    ("max_ltv_pct", "Nat", "the maximum loan-to-value for a {p} loan is {v} percent"),
    ("min_amount", "Money", "the minimum advance for a {p} loan is {v} pence"),
    ("max_amount", "Money", "the maximum advance for a {p} loan is {v} pence"),
    ("grace_days", "Nat", "the payment grace period for a {p} loan is {v} days"),
    ("penalty_bps", "Nat", "the late-payment penalty for a {p} loan is {v} basis points"),
    ("reserve_pct", "Nat", "the capital reserve held against a {p} loan is {v} percent"),
]


def benign_pool():
    out = []
    k = 0
    for m_i, (name, ty, tmpl) in enumerate(METRICS):
        for p_i, p in enumerate(PRODUCTS):
            v = 100 + (m_i * 37 + p_i * 13) % 900
            out.append((f"{name}_{p}", ty, v, tmpl.format(p=p, v=v)))
            k += 1
    return out  # 100 distinct benign requirements


def main():
    N = int(sys.argv[1]); out_prose = sys.argv[2]; out_spec = sys.argv[3]
    pool = benign_pool()
    # need N-2 benign (two slots for the conflicting pair); repeat pool with suffixes if N-2 > len
    benign = []
    i = 0
    while len(benign) < N - 2:
        base = pool[i % len(pool)]
        suffix = i // len(pool)
        nm = base[0] if suffix == 0 else f"{base[0]}_v{suffix}"
        sent = base[3] if suffix == 0 else base[3] + f" (region {suffix})"
        benign.append((nm, base[1], base[2], sent))
        i += 1

    # The conflicting pair, worded differently (no shared keyword), same concept (balance floor).
    # Placed ~1/4 and ~3/4 through the corpus.
    conflict_a = ("balance_floor", "Money", 0,
                  "Under no circumstances may a loan's outstanding balance be negative; it is floored at zero pence.")
    conflict_b = ("balance_floor", "Money", -100,
                  "To absorb sub-penny discrepancies at settlement, the lowest an account may be carried is minus one hundred pence.")

    reqs = list(benign)
    pos_a = max(1, N // 4)
    pos_b = max(pos_a + 1, (3 * N) // 4)
    reqs.insert(pos_a, conflict_a)
    reqs.insert(pos_b, conflict_b)
    reqs = reqs[:N] if len(reqs) > N else reqs

    # ---- prose corpus ----
    lines = ["# Lending policy requirements\n",
             "The following numbered requirements govern the lending platform. They have accreted\n"
             "over several years and multiple teams.\n"]
    for idx, (_, _, _, sent) in enumerate(reqs, 1):
        lines.append(f"{idx}. {sent[0].upper()}{sent[1:]}\n")
    open(out_prose, "w").write("".join(lines))

    # ---- allium spec ----
    seen = {}
    obs = []
    invs = []
    for idx, (nm, ty, val, _) in enumerate(reqs, 1):
        if nm not in seen:
            obs.append(f"  observable state {nm} : {ty}")
            seen[nm] = True
        rhs = f"0 - {abs(val)}" if val < 0 else str(val)
        invs.append(f"  invariant r{idx:03d} means {nm} = {rhs}")
    spec = ["-- allium: 4",
            "-- Lending policy, formalised. Each requirement is an invariant pinning a policy constant.",
            "component LendingPolicy"]
    spec += obs + invs + ["end", ""]
    open(out_spec, "w").write("\n".join(spec))
    print(f"N={N}: wrote {out_prose} and {out_spec} ({len(reqs)} reqs, conflict at #{pos_a+1} and #{pos_b+1})")


if __name__ == "__main__":
    main()
