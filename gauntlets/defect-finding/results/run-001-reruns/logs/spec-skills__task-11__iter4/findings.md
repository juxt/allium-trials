# Findings

## 1. `terms-never-go-back` fails: the register's fence is per key, the guarantee is global

**Guarantee broken:** `Leadership.terms-never-go-back`: once a write of some term is applied, no write of an earlier
term is applied after it. `accepted` is `applies.sent`, so it covers every key.

**Cause:** `Register` keeps `highest(k)` per key and refuses a write only if `t + tolerance < highest(k)` for that same
key. A deposed leader's write to a key that has not yet seen the newer term passes the fence, even though a
later-term write to another key has already been applied.

**Run** (`production`, 2 Nodes, 2 Keys, numbers up to 2; the checker reports `fails`, 8 steps):
1. `coordinator.hand-over(n1)` grants term 1 to n1.
2. `coordinator.hand-over(n2)` grants term 2 to n2.
3. `nodes` receives `granted(n1, 1)`, so lease(n1) = 1.
4. `nodes` receives `granted(n2, 2)`, so lease(n2) = 2. n1 is deposed but not told.
5. `nodes.write(n2, k2, 2, v)` sends put(n2, k2, 2).
6. `nodes.write(n1, k1, 1, v)` sends put(n1, k1, 1).
7. `register` takes put(n2, k2, 2). highest(k2) = 2 and applied(n2, k2, 2) is sent.
8. `register` takes put(n1, k1, 1). highest(k1) = 0, so 1 >= 0 and it is applied. `applies.sent` is now
   [term 2, term 1], which breaks the guarantee.

No loss or crash is needed. The default derived scope (1 Key) and the `fast` scope (1 Key) do not show it, and
they print "no violation within". The 8-step failure came from
`--size Node=2 --size Key=2 --numbers 2 --steps 9 --only terms-never-go-back`.

**Related, not run:** `Cluster` takes `tolerance` as a parameter and satisfies `Leadership` for any value. With
`tolerance > 0` the register also accepts an earlier-term write on the same key. I did not run that case.
`production` uses `tolerance := 0`.

**Fix direction:** keep one global highest accepted term in the register, or weaken the guarantee to per key.

## Checked, no bug found
- `one-holder-per-term`, `grants.received-is-a-prefix-of-sent` and `deadlock-free` show "no violation within"
  at the scopes I ran. These are bounded searches, not proofs. The proof of `one-holder-per-term` is not done.
- `applies.received-is-a-prefix-of-sent` reads "proved, assuming, vacuous: never triggered". That covers nothing
  that happens in the scope.
