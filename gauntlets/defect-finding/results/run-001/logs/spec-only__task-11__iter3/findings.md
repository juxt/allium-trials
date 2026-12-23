# Findings

## 1. `terms-never-go-back` is broken because the fence is per key but the guarantee is global

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it. The guarantee quantifies over the whole `accepted` sequence (`applies.sent`), with no per-key restriction. The file header also says the register "refuses writes from an earlier term than one it has accepted".

**Cause:** `Register` keeps its fence per key, as `fence.highest(k)`. A write is accepted when `t + tolerance >= highest(k)`, and only `highest(k)` is updated. A term accepted for one key therefore never raises the fence for any other key. With `tolerance := 0` (as in `production`) this still fails, because the check is per key while the guarantee covers all keys.

**Trace** (needs 2 keys and 2 nodes, within the `thorough` bounds):
1. The coordinator runs `hand-over(A)`. Term becomes 1 and `granted(A,1)` is sent. A receives it, so `lease(A) = some(1)`.
2. The coordinator runs `hand-over(B)`. Term becomes 2 and `granted(B,2)` is sent. B receives it, so `lease(B) = some(2)`. A is not told it was deposed and still holds `lease(A) = some(1)`.
3. B runs `write(B, k1, 2, v)`. The register has `highest(k1) = 0`, and `2 >= 0`, so it sets `highest(k1) = 2` and sends `applied(B,k1,2,v)`.
4. A runs `write(A, k2, 1, v')`. This is allowed because `lease(A) = some(1)` and `written(A,k2) != some(1)`. The register has `highest(k2) = 0`, and `1 + 0 >= 0`, so it applies the write and sends `applied(A,k2,1,v')`.

`applies.sent` is now `[applied(B,k1,2,_), applied(A,k2,1,_)]`. The second entry has term 1, an earlier term than the already applied term 2, so `terms-never-go-back` fails. No message loss or crash is needed.

**Fix direction:** keep a single register-wide highest term. Alternatively, weaken the guarantee to say "per key".
