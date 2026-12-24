# Findings

## Bug: `terms-never-go-back` is broken because the register's fence is per key

**Guarantee broken:** `Leadership.terms-never-go-back`. It says that once a write of some term is applied, no write of an earlier term is applied after it. The contract states this over the whole sequence `applies.sent`, with no per-key qualifier.

**Cause:** `Register` keeps `highest(k)` per key and refuses a write only when `t + tolerance < highest(k)` for that write's own key. A write of an older term on a different key is therefore never compared with anything. A deposed node can still write, and the spec says it is not told. Its write is accepted whenever the key is one that no newer term has written.

**Reproduction.** I used `production` (tolerance 0, lossy world) and the scope `--size 2 --numbers 2 --steps 10`. The checker reports a violation in 8 steps:
1. `coordinator.hand-over(n1)` grants term 1 to n1.
2. `coordinator.hand-over(n2)` grants term 2 to n2.
3. `nodes` receives `granted(n1, 1)`, so n1 has lease 1.
4. `nodes` receives `granted(n2, 2)`, so n2 has lease 2.
5. n2 writes `put(n2, k2, 2, v)`.
6. The deposed n1 writes `put(n1, k1, 1, v)`. Its lease still reads 1, and it has not written k1.
7. The register receives the term-2 write. `highest(k2)` becomes 2, and `applied(n2, k2, 2)` is emitted.
8. The register receives the term-1 write. `highest(k1)` is 0, so `1 + 0 >= 0` holds. `applied(n1, k1, 1)` is emitted after `applied(…, 2)`, so the terms go backwards.

The default scope (1 key) shows no violation. The `thorough` scope and the larger scope above both fail this claim.

**Secondary issue:** `tolerance` makes the same-key problem possible too. With tolerance greater than 0, a term-`t` write is accepted after a term-`t+tolerance` write on the same key. `production` sets tolerance to 0, so I did not confirm this case with a run.

**Fix:** keep one global highest term in the register, not one per key. Alternatively, weaken the contract to apply per key. Set tolerance to 0 in any case.

## Other claims
`one-holder-per-term`, `grants.received-is-a-prefix-of-sent` and `deadlock-free` showed no violation within the scopes I ran. These are bounded searches, not proofs.
