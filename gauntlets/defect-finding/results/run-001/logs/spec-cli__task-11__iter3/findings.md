# Findings

## Bug: `terms-never-go-back` is violated (fencing is per key, guarantee is global)

**Guarantee broken:** `Leadership.terms-never-go-back` — once a write of some term is applied, no write of an earlier term is applied after it. The guarantee looks at every `Applied` event, whatever the key.

**Cause:** `Register` keeps its fence as `highest(k)`, one value per key. A write is refused only if its term is below the highest term already accepted for that same key. A deposed node can therefore write an older term to a different key, and the register applies it after a newer term was applied elsewhere.

**Counterexample** (found by `allium-explore`, 8 steps, production config, 2 Nodes, 2 Keys, numbers up to 2):
1. `hand-over(n1)` grants term 1 to n1.
2. `hand-over(n2)` grants term 2 to n2.
3. n1 receives `granted(n1,1)`.
4. n2 receives `granted(n2,2)`.
5. n2 writes `put(n2,k2,2,v)`.
6. n1, which has been deposed but doesn't know it, writes `put(n1,k1,1,v)`.
7. The register receives the term-2 write to k2 and applies it. `highest(k2)` becomes 2.
8. The register receives the term-1 write to k1. `highest(k1)` is 0, so `1 + 0 >= 0` holds and it is applied.

The applied sequence is `[applied(n2,k2,2), applied(n1,k1,1)]`, so term 1 is applied after term 2. No crashes or message losses are needed.

**Not confirmed:** the checker's default scope (numbers up to 1, 10 steps) misses this. I found it with `--numbers 2 --steps 12 --size Node=2 --size Key=2`. I did not look into the `tolerance` parameter separately. `production` uses `tolerance := 0`, so it isn't the cause here.

I found no other violations. `one-holder-per-term` showed none within scope and was not proved for every size.
