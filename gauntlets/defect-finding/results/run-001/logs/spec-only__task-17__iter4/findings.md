# Findings

## 1. `terms-never-go-back` broken by `tolerance` in `Register` (spec.allium:83)

**Guarantee broken:** `terms-never-go-back`: once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` accepts a write when `t + tolerance >= highest`. The `production` cluster uses `tolerance := 1`, so a write one term behind `highest` is accepted. The register then sets `highest := t`, which lowers the fence. The spec says the register refuses writes from an earlier term than one it has accepted. The check does not enforce that.

**Steps (nodes A and B, key k, `production`):**
1. `Coordinator.hand-over(A)` sets term to 1 and sends `granted(A,1)`.
2. `Coordinator.hand-over(B)` sets term to 2 and sends `granted(B,2)`.
3. `Nodes` receives both grants, so `lease(A)=some(1)` and `lease(B)=some(2)`.
4. B writes `put(B,k,2,v)`. The register checks `2+1 >= 0`, sets `highest=2`, and sends `applied(B,k,2,v)`.
5. A, the deposed node, which is not told, writes `put(A,k,1,v')`. The register checks `1+1 >= 2`, which is true. It sets `highest := 1` and sends `applied(A,k,1,v')`.

`applies.sent` now holds an applied term 2 followed by an applied term 1, so the guarantee fails. The fence has also dropped from 2 to 1. A further stale write with term 0 would then be accepted too, and so would a term 1 write after it.

**Fix:** Require `t >= highest`, which is tolerance 0. Also set `highest := max(highest, t)`.
