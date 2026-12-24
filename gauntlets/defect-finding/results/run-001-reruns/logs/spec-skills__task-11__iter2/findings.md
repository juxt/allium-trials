# Findings

Checked with `allium-explore spec.allium --libraries libraries --scope thorough --steps 10 --size Node=2`.
The default scope (1 Key, 6 steps) shows nothing. The `thorough` scope reports `terms-never-go-back` as **fails (8 steps)**.

## Bug: `terms-never-go-back` is global, but the register fences each key separately

**Guarantee broken:** `terms-never-go-back` says that once a write of some term is applied, no write of an earlier term is applied after it. It is stated over the whole `applies.sent` sequence, not per key.

**Cause:** `Register` keeps `highest(k)` per key. A write is refused only if `t + tolerance < highest(k)` for its own key `k`. A write for a different key is checked against that key's highest, which may still be 0. A deposed node can therefore get a stale-term write applied after a newer term's write to another key.

**Run** (2 Nodes, 2 Keys, `production`, tolerance 0, no crashes or losses needed):
1. `hand-over(n1)` grants term 1 to n1.
2. `hand-over(n2)` grants term 2 to n2. n1 is now deposed but is not told.
3. `nodes` receives `granted(n1, 1)`, so n1's lease is term 1.
4. `nodes` receives `granted(n2, 2)`, so n2's lease is term 2.
5. n2 writes `put(n2, k2, 2, v)`.
6. n1 writes `put(n1, k1, 1, v)`. It still holds a term-1 lease and has not written k1.
7. `register` receives the term-2 write. It applies it and sets `highest(k2) = 2`.
8. `register` receives the term-1 write. `highest(k1)` is 0, so `1 >= 0` and it applies the write.

`applies.sent` is now `[applied(n2,k2,2), applied(n1,k1,1)]`. The term-1 write is applied after the term-2 write, so the guarantee is broken.

**Fix options:** keep one fence for the whole register (a single highest term), or weaken the guarantee to hold per key.

## Not reported
- `one-holder-per-term`, `grants.received-is-a-prefix-of-sent` and `deadlock-free` read "no violation within" the scope. That is not a proof. `one-holder-per-term` has an open proof obligation.
- `applies.received-is-a-prefix-of-sent` is "proved, assuming, vacuous: never triggered".
- `tolerance > 0` would also break `terms-never-go-back` on a single key. I did not report that, because `production` uses tolerance 0.
- The run is not clean: the ledger lists 6 placeholders the tool cannot read. Verdicts entered as 1 proved, 4 explored, 0 trusted (default scope).
