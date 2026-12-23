# Findings

## 1. `terms-never-go-back` is broken: the register's fence is per key, the guarantee is global

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` keeps `highest(k)` per key and refuses a write only if `t + tolerance < highest(k)` for that key. The guarantee is about the whole `applies` sequence across all keys. A deposed node with an old term can write to a key the newer leader has not touched, and the register accepts it after a higher-term write to another key. (`tolerance := 0` in `production`, so a nonzero tolerance is not the cause.)

**Run** (2 Node, 2 Key, numbers up to 2; the checker found it as the shortest counterexample, 8 steps):
1. `coordinator.hand-over(n1)` grants term 1 to n1.
2. `coordinator.hand-over(n2)` grants term 2 to n2.
3. `nodes` receive `granted(n1,1)`, so n1's lease is 1.
4. `nodes` receive `granted(n2,2)`, so n2's lease is 2.
5. `nodes.write(n2, k2, term 2)` is sent.
6. `nodes.write(n1, k1, term 1)` is sent. n1 is deposed but not told, so it still writes.
7. `register` receives put(n2,k2,2). `highest(k2)` becomes 2, and `applied(n2,k2,2)` is emitted.
8. `register` receives put(n1,k1,1). `highest(k1)` is 0, so 1 >= 0 passes. `applied(n1,k1,1)` is emitted after a term-2 apply.

`accepted` is now [term 2, term 1], so the guarantee is violated.

**Reproduce:** `allium-explore spec.allium --libraries libraries --size Node=2 --size Key=2 --numbers 2 --steps 9`

The default scope (`--numbers 1`) hides it, because term 2 is out of range and the run is cut.

**Fix:** keep one register-wide highest term, or restate the guarantee per key.
