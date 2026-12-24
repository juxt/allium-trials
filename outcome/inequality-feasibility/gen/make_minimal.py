"""Generate a GENUINELY MINIMAL infeasible inequality system: every one of the k+1 constraints is
essential (removing any one makes it feasible), so no shortcut / dominating subset exists — the
model must find the full (k+1)-term Farkas certificate. Non-uniform coefficients via per-variable
scaling so the weights are not trivially 1.

Construction (the "all-but-one" simplex, scaled):
  vars y_0..y_{n-1}, scale s_j > 0. Let x_j = s_j * y_j implicitly via coefficients.
  For i in 0..n-1:  U_i:  sum_{j != i} s_j * y_j  <=  (n-2) * C          (upper, one var omitted)
  L:                      sum_j       s_j * y_j  >=  (n-1) * C           (lower, all vars)
  With C > 0 this is infeasible and minimal: removing L -> all-zero works; removing any U_i ->
  put all weight on y_i (scaled) to meet L without violating the remaining U's.
Decoys on disjoint variables pad to N. Emits prose + allium.

Usage: python3 make_minimal.py <k> <N> <seed> <out_prose.md> <out_spec.allium>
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
    n = k                                    # n vars, n upper bounds + 1 lower = k+1 core
    s = [rng.r(2, 9) for _ in range(n)]      # non-uniform per-variable scales
    C = rng.r(20, 40)
    uvars = [f"a{j}" for j in range(n)]
    cons = []
    for i in range(n):                       # U_i: omit var i
        coef = [0 if j == i else s[j] for j in range(n)]
        cons.append((coef, "<=", (n - 2) * C))
    cons.append(([s[j] for j in range(n)], ">=", (n - 1) * C))   # L
    core_n = len(cons)

    dvars = []; di = 0
    while len(cons) < N:
        v = f"d{di}"; dvars.append(v); di += 1
        cons.append(([("D", v, rng.r(1, 3))], "<=", rng.r(50, 200)))
        if len(cons) < N:
            cons.append(([("D", v, rng.r(1, 3))], ">=", rng.r(1, 10)))
    cons = cons[:N]
    for i in range(len(cons) - 1, 0, -1):
        j = rng.nxt() % (i + 1); cons[i], cons[j] = cons[j], cons[i]

    def tp(coef):
        if coef and isinstance(coef[0], tuple):
            _, v, c = coef[0]; return f"{c}*{v}" if c != 1 else v
        return " + ".join(f"{c}*{uvars[j]}" if c != 1 else uvars[j] for j, c in enumerate(coef) if c)

    def ta(coef):
        if coef and isinstance(coef[0], tuple):
            _, v, c = coef[0]; return f"{c} * {v}" if c != 1 else v
        return " + ".join(f"{c} * {uvars[j]}" if c != 1 else uvars[j] for j, c in enumerate(coef) if c)

    lines = ["# Capital allocation limits\n", "Numbered constraints (all quantities are non-negative integers).\n"]
    for i, (coef, op, rhs) in enumerate(cons, 1):
        lines.append(f"{i}. {tp(coef)} {'must not exceed' if op=='<=' else 'must be at least'} {rhs}.\n")
    open(out_prose, "w").write("".join(lines))

    obs = [f"  observable state {v} : Nat" for v in uvars + dvars]
    invs = [f"  invariant k{i:04d} means {ta(coef)} {op} {rhs}" for i, (coef, op, rhs) in enumerate(cons, 1)]
    open(out_spec, "w").write("\n".join(["-- allium: 4", "component Allocation"] + obs + invs + ["end", ""]))
    print(f"k={k} N={N} seed={seed}: {len(cons)} cons, {n} core vars, scales {s}, C={C}. IIS = {core_n} (minimal).")


if __name__ == "__main__":
    main()
