# Findings

## 1. `terms-never-go-back` fails: the register's fence is per key, the guarantee is global

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it. The contract quantifies over the whole `accepted` sequence, which covers every key.

**Cause:** `Register` keeps `highest(k)` per key and refuses a write only when `t + tolerance < highest(k)` for that write's own key. A stale write to a key that has not yet seen a newer term is therefore applied, even though a newer term was already applied to another key.

**Run** (2 nodes, 2 keys, production design with `tolerance := 0`):
1. `hand-over(n1)` grants term 1 to n1.
2. `hand-over(n2)` grants term 2 to n2. n1 is deposed but not told.
3. `Nodes` receives both grants. `lease(n1) = 1` and `lease(n2) = 2`.
4. n2 writes `put(n2, k1, 2, v)`. The register applies it and sets `highest(k1) = 2`.
5. The deposed n1 writes `put(n1, k2, 1, v)`. The check is `1 + 0 >= highest(k2) = 0`, so it is applied.
6. `accepted` is now [applied term 2, applied term 1]. The term-1 write was applied after the term-2 write, so the guarantee is broken.

**Checker:** `allium-explore spec.allium --libraries libraries --size Node=2 --size Key=2 --numbers 2 --steps 10` printed `terms-never-go-back  fails  8` (an 8-step counterexample). I did not read the step-by-step trace. The run above is my own reconstruction of that failure.

**Scope:** at the default scope (1 Node, 1 Key) and at `--scope fast`, the same claim read `no violation within`, because one key cannot show it.

**Fix direction (my suggestion, not checked):** keep a single register-wide highest term, or weaken the guarantee to apply per key.

## Not reported
`one-holder-per-term` and `deadlock-free` read `no violation within` at the scopes I ran. The scopes were the default (1 Node, 1 Key), `--scope fast`, `--scope thorough`, `--size 3 --steps 10`, and 2 Nodes and 2 Keys at 10 steps. `--scope thorough` also printed `terms-never-go-back  fails  8`, matching finding 1. I report no bug for the other claims.
