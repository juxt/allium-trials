# Findings

## 1. `terms-never-go-back` fails: the fence is per key, the guarantee is global

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it. The guarantee quantifies over all of `applies.sent`, whatever the key.

**Cause:** `Register` keeps `fence.highest(k)` separately for each key. It refuses a write only if `t + tolerance < highest(k)` for that write's own key. A deposed node's write to a different key than the new leader has written is never compared with the higher term. The register applies it, so a lower term is applied after a higher one.

**Run** (the checker's shortest counterexample, 8 steps; `production`, `--scope thorough`, 2 Nodes, 2 Keys, tolerance 0):
1. `coordinator.hand-over(n1)` gives term 1, holder n1, and sends `granted(n1,1)`.
2. `coordinator.hand-over(n2)` gives term 2, holder n2, and sends `granted(n2,2)`.
3. `nodes` receives `granted(n1,1)`, so `lease(n1) = 1`.
4. `nodes` receives `granted(n2,2)`, so `lease(n2) = 2`. The deposed n1 still holds its lease, because nothing revokes it.
5. `nodes.write(n2, k2, 2, v)` sends a write with term 2 to key k2.
6. `nodes.write(n1, k1, 1, v)` sends a write with term 1 to key k1.
7. `register` receives `put(n2,k2,2)`. `highest(k2)` goes 0 to 2, and `applied(n2,k2,2)` is sent.
8. `register` receives `put(n1,k1,1)`. `highest(k1)` is 0, so `1 >= 0` and the write is applied. `applied(n1,k1,1)` is sent after `applied(n2,k2,2)`, so a term-1 write is applied after a term-2 write.

No crashes or message loss are needed. The default scope, with 1 Key, and the `fast` scope show no violation, because a single key hides this.

**Fix direction:** keep one register-wide highest term, or weaken the guarantee to apply per key.

## Not reported
- `tolerance > 0` would also break the guarantee. `production` uses 0, so I did not report it as a separate bug.
- `one-holder-per-term` and the deadlock check had no violation. The search was cut short at 16 steps in the thorough scope.
