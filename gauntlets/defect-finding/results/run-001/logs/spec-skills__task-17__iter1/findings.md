# Findings

## 1. `terms-never-go-back` broken by `tolerance := 1` in `production`

**Guarantee:** `Leadership.terms-never-go-back`: once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** `Register` accepts a write when `t + tolerance >= highest`. With `tolerance = 1`, which `production` uses, a write one term behind `highest` is accepted and applied. It also lowers `highest` (`highest := t`) and overwrites the value. The spec's intent is to refuse earlier terms, and only `tolerance = 0` does that. The register also never keeps the maximum, so after one stale write it accepts further stale ones.

**Run** (the checker printed this as a counterexample, "fails (8 steps)"; scope: 2 Nodes, 1 Key, numbers up to 2, up to 12 steps, `production` with `tolerance := 1`):
1. `coordinator.hand-over(n1)` grants term 1 to n1.
2. `coordinator.hand-over(n2)` grants term 2 to n2.
3. `nodes` receives `granted(n1,1)` and sets lease(n1)=1.
4. `nodes` receives `granted(n2,2)` and sets lease(n2)=2.
5. `nodes.write` sends `put(n2,k1,2,v)`.
6. The deposed n1 is not told, and `nodes.write` sends `put(n1,k1,1,v)`.
7. `register` receives the term 2 write. highest becomes 2 and `applied(n2,k1,2,v)` is sent.
8. `register` receives the term 1 write. 1+1 >= 2, so it is applied: highest drops from 2 to 1, `applied(n1,k1,1,v)` is sent, and the term 1 value overwrites the term 2 value.

`applies.sent` is now [term 2, term 1], so the guarantee fails.

**Fix direction:** use a strict check (`t >= highest`, or `tolerance = 0`), and never lower `highest`.

## Checked, no bug found
- `one-holder-per-term`, `grants.received-is-a-prefix-of-sent` and `deadlock-free` showed "no violation within" at the default scope. This is a search within a scope, not a proof.
- `terms-never-go-back` also showed "no violation within" at the default scope (1 Node, 6 steps), which is too small to reach the failure above.
- The wider run was cut short for the other claims ("unknown within").
- In the wider run the checker reported the run as not clean (a proof search was not rerun, and 6 placeholders were not read).
