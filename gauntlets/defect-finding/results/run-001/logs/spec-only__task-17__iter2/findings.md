# Findings

## 1. `terms-never-go-back` is broken by `tolerance` in `Register` (spec.allium:81-89, 140)

**Guarantee broken:** `Leadership.terms-never-go-back`: once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` applies a write when `t + tolerance >= highest`. With `tolerance := 1` (as in `production`), a write one term behind `highest` is applied. The `true` branch also sets `highest := t`, so `highest` can move down as well as up.

**Run (production, no crashes or losses needed):**
1. The coordinator runs `hand-over(n1)`. This sets term to 1 and sends `granted(n1, 1)`.
2. The coordinator runs `hand-over(n2)`. This sets term to 2 and sends `granted(n2, 2)`.
3. `Nodes` receives both grants, so `lease(n1) = some(1)` and `lease(n2) = some(2)`. Nobody tells n1 it was deposed.
4. n2 runs `write(n2, k, 2, v)`. The register checks 2+1 >= 0, so it applies the write. `highest` becomes 2 and `applied(n2, k, 2, v)` is sent.
5. n1 runs `write(n1, k, 1, v')`, which is allowed because `lease(n1) == some(1)`. The register checks 1+1 >= 2, which is true, so it applies the write. `highest` drops to 1 and `applied(n1, k, 1, v')` is sent.

`accepted` now holds a term-2 entry followed by a term-1 entry, which violates the guarantee. The deposed leader's write overwrote the newer leader's value.

A second effect of the same code is that `highest := t` lowers the fence. After step 5 a term-0 write, or any later term-1 write, is judged against 1 instead of 2.

**Fix direction:** require `t >= highest`, which means tolerance 0. Set `highest := max(highest, t)`.
