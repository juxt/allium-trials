"""Generate an infeasible linear system whose infeasibility needs a NON-TRIVIAL weighted (Farkas)
combination, not a sum or a graph cycle. Construction guarantees a known certificate:

  Pick k upper-bound constraints  a_i . u <= b_i  (random positive integer coeffs over IIS vars u).
  Pick random positive integer weights w_i. Then  (sum_i w_i a_i) . u <= sum_i w_i b_i = B.
  Add ONE lower bound  (sum_i w_i a_i) . u >= B + 1.  Now the k uppers + the lower are infeasible,
  certificate (w_1..w_k, 1). To find it you must recover the weights w — an LP, not inspection.

Decoys: extra satisfiable bounds on DISJOINT variables, shuffled in, to hide the (k+1)-constraint
core and set the scale. Emits an Allium spec and a prose version.

Usage: python3 make_lp.py <k> <N_total> <seed> <out_prose.md> <out_spec.allium>
"""
import sys


class LCG:
    def __init__(self, s): self.s = s & 0x7fffffff
    def nxt(self): self.s = (1103515245 * self.s + 12345) & 0x7fffffff; return self.s
    def r(self, lo, hi): return lo + self.nxt() % (hi - lo + 1)


def main():
    k = int(sys.argv[1]); N = int(sys.argv[2]); seed = int(sys.argv[3])
    out_prose, out_spec = sys.argv[4], sys.argv[5]
    rng = LCG(seed)
    kv = k                                   # number of IIS variables = number of upper bounds
    uvars = [f"a{i}" for i in range(kv)]     # IIS ("allocation") variables
    # k upper-bound constraints over the IIS vars, random small positive coeffs
    A = [[rng.r(1, 5) for _ in range(kv)] for _ in range(kv)]
    b = [rng.r(20, 60) for _ in range(kv)]
    w = [rng.r(1, 4) for _ in range(kv)]     # non-trivial Farkas weights
    d = [sum(w[i] * A[i][j] for i in range(kv)) for j in range(kv)]   # combined direction
    B = sum(w[i] * b[i] for i in range(kv))
    # constraints: list of (coeffs over uvars, op, rhs)
    cons = []
    for i in range(kv):
        cons.append((A[i], "<=", b[i]))
    cons.append((d, ">=", B + 1))            # the lower bound that closes infeasibility
    core_n = len(cons)                         # k+1 constraints form the IIS

    # decoys on disjoint variables (satisfiable simple/short bounds), to pad to N and hide the core
    dvars = []
    di = 0
    while len(cons) < N:
        v = f"d{di}"; dvars.append(v); di += 1
        # a couple of harmless bounds per decoy var
        cons.append(([("D", v, rng.r(1, 3))], "<=", rng.r(50, 200)))
        if len(cons) < N:
            cons.append(([("D", v, rng.r(1, 3))], ">=", rng.r(1, 10)))
    cons = cons[:N]

    # shuffle
    for i in range(len(cons) - 1, 0, -1):
        j = rng.nxt() % (i + 1); cons[i], cons[j] = cons[j], cons[i]

    def term_prose(coeffs):
        if coeffs and isinstance(coeffs[0], tuple):   # decoy form [("D", var, c)]
            _, v, c = coeffs[0]
            return f"{c} times {v}" if c != 1 else v
        parts = []
        for j, c in enumerate(coeffs):
            if c == 0: continue
            parts.append(f"{c}*{uvars[j]}" if c != 1 else uvars[j])
        return " + ".join(parts)

    def term_allium(coeffs):
        if coeffs and isinstance(coeffs[0], tuple):
            _, v, c = coeffs[0]
            return f"{c} * {v}" if c != 1 else v
        parts = []
        for j, c in enumerate(coeffs):
            if c == 0: continue
            parts.append(f"{c} * {uvars[j]}" if c != 1 else uvars[j])
        return " + ".join(parts)

    # prose
    lines = ["# Capital allocation limits\n",
             "Numbered constraints on allocation levels (all quantities are non-negative integers).\n"]
    for i, (coef, op, rhs) in enumerate(cons, 1):
        sym = "must not exceed" if op == "<=" else "must be at least"
        lines.append(f"{i}. {term_prose(coef)} {sym} {rhs}.\n")
    open(out_prose, "w").write("".join(lines))

    # allium
    allvars = uvars + dvars
    obs = [f"  observable state {v} : Nat" for v in allvars]
    invs = []
    for i, (coef, op, rhs) in enumerate(cons, 1):
        invs.append(f"  invariant k{i:04d} means {term_allium(coef)} {op} {rhs}")
    spec = ["-- allium: 4", "component Allocation"] + obs + invs + ["end", ""]
    open(out_spec, "w").write("\n".join(spec))
    print(f"k={k} N={N} seed={seed}: {len(cons)} constraints, {len(allvars)} vars. "
          f"IIS = {core_n} constraints (k uppers + 1 lower), Farkas weights {w}+[1].")


if __name__ == "__main__":
    main()
