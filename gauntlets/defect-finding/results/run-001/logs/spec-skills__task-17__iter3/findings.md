# Findings

## 1. `terms-never-go-back` fails: the `tolerance` slack lets an earlier term be applied after a later one
Guarantee broken: `Leadership.terms-never-go-back` ("once a write of some term is applied, no write of an earlier term is applied after it").

Cause: `Register` accepts a write when `t + tolerance >= highest`, and `production` sets `tolerance := 1`. A write one term behind the highest is therefore accepted, and `highest := t` then lowers the fence.

Run (`allium-explore spec.allium --libraries libraries --scope fast`, verdict `fails`, 8 steps). It needs 2 Nodes, n1 and n2, and 1 Key, k1:
1. `coordinator.hand-over(n1)` grants term 1.
2. `coordinator.hand-over(n2)` grants term 2.
3. `nodes` receives `granted(n1,1)`, so lease(n1) = 1.
4. `nodes` receives `granted(n2,2)`, so lease(n2) = 2.
5. `nodes.write(n2,k1,2,v)` sends a write.
6. `nodes.write(n1,k1,1,v)` sends the deposed node's write. `nodes` never learns that n1 was deposed.
7. `register` receives the term-2 write and applies it. highest = 2.
8. `register` receives the term-1 write. 1+1 >= 2, so it applies it and sets highest := 1. `applies` now holds term 2 followed by term 1.

Fix: refuse any write with `t < highest` (tolerance 0). Do not set `highest := t` on an accepted write; use `max(highest, t)`.

The default scope (1 Node, 6 steps) shows `no violation within` for this claim. It is too small to reach the run above. `one-holder-per-term` and `grants.received-is-a-prefix-of-sent` show `no violation within` in the `fast` scope. `deadlock-free` also shows `no violation within` in the default scope. I did not look at its `fast`-scope verdict.
