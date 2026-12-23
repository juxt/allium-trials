# Findings

## 1. `terms-never-go-back` is broken by the register's tolerance check (`spec.allium`, `Register`, `production` with `tolerance := 1`)

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term may be applied after it.

**Cause:** `Register` accepts a write when `t + tolerance >= highest`. With `tolerance = 1`, a write from the term just before `highest` passes. The accept branch then runs `highest := t`, so it also lowers the fence. The check is not a strict "refuse earlier terms" check, which the header comment promises ("refuses writes from an earlier term than one it has accepted"). The fence can also move backwards.

**Trace (`production`, no crashes or losses needed):**
1. `Coordinator.hand-over(A)` sets term 1 and sends `granted(A, 1)`. `Nodes` sets `lease(A) = some(1)`.
2. `Coordinator.hand-over(B)` sets term 2 and sends `granted(B, 2)`. `Nodes` sets `lease(B) = some(2)`. A is deposed but isn't told, and its lease is still 1.
3. `Nodes.write(B, k, 2, v)` sends `put(B, k, 2, v)`. `Register` checks `2 + 1 >= 0`, so it applies the write and sets `highest = 2`. `applies` now holds `applied(B, k, 2, v)`.
4. `Nodes.write(A, k, 1, v')` is allowed, because `lease(A) == some(1)` and `written(A, k)` is none. It sends `put(A, k, 1, v')`.
5. `Register` checks `1 + 1 >= 2`, which is true. It applies the write, sets `highest := 1` and sends `applied(A, k, 1, v')`.

`accepted` now has `applied(..., term 2)` followed by `applied(..., term 1)`. For `a` = the term-1 entry, `b` = the term-2 entry is in `take-before(a)` and `b.term <= a.term` is false, so the guarantee fails.

**Further effect:** because `highest` drops to 1, a term-0 or term-1 write can then pass again. A repeated drop-and-accept sequence makes it worse.

**Fix direction:** require `t >= highest`, which means tolerance 0. Also never lower `highest`, for example `highest := max(highest, t)`.

## Checked and not reported
- `one-holder-per-term` holds. `term` and `holder` live in a transactional store that survives a crash, and `hand-over` increments the term and sends the grant in one action.
