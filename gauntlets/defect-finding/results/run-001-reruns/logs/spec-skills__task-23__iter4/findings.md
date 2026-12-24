# Findings

## 1. `terms-never-go-back` is broken: the register's high-water mark is volatile

Guarantee broken: `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

Cause: `Register` keeps `highest` in `cache`, which is `Memory |> fails-with(register-machine)`. A crash of the register machine resets `highest` to 0, so the fence is lost. The durable store `fence` holds only the values and not the term.

Steps (taken from the checker's 9-step counterexample, with `--scope thorough --steps 12`, 2 Nodes, 1 Key, production tolerance 0):
1. `coordinator.hand-over(n1)` grants term 1 to n1.
2. `coordinator.hand-over(n2)` grants term 2 to n2.
3. `nodes` receive both grants: `grants.receive` for `granted(n1,1)`, then for `granted(n2,2)`.
4. n2 sends `put(n2,k1,2,v)`. n1, deposed but not told, sends `put(n1,k1,1,v)`.
5. The register receives the term-2 put. It applies it and sets `highest = 2`.
6. `cache.process-restarts` runs, so `register.highest` goes from 2 to 0.
7. The register receives the term-1 put. The test `1 + 0 >= 0` passes, so it applies it and sends `applied(n1,k1,1,v)`.

`applies.sent` now holds term 2 and then term 1, which breaks the guarantee.

Checker verdict: `terms-never-go-back` "fails (9 steps)" at the thorough scope. At the default scope it printed "no violation within", because that scope has only 1 Node.

Fix: keep `highest` in the durable `fence` store.

## 2. `tolerance` weakens the fence (not run)

The accept test is `t + tolerance >= highest`. For any `tolerance > 0` it accepts a stale term, and it then also lowers `highest := t`. This breaks `terms-never-go-back` directly. `production` uses `tolerance := 0`, so I did not run this case, and I list it only as a design note.
