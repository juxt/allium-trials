# Findings

## Bug 1: `terms-never-go-back` fails when there is more than one key

Checker verdict: `terms-never-go-back` **fails (8 steps)**. I ran
`allium-explore spec.allium --libraries libraries --size Node=2 --size Key=2 --numbers 2 --steps 9 --no-cache --only terms-never-go-back`.
I did not read the step-by-step run in the full detail. The sequence below is my own reading of the spec.

Guarantee broken: "Once a write of some term is applied, no write of an earlier term is applied after it."

The guarantee compares terms across all applied writes, whatever their key. The register only fences per key, because it compares `t + tolerance >= highest(k)` against `fence.highest(k)`.

Sequence, with two nodes n1 and n2 and two keys k1 and k2:
1. `coordinator.hand-over(n1)` grants term 1. `nodes` receives it, so n1 holds a lease for term 1.
2. `coordinator.hand-over(n2)` grants term 2. `nodes` receives it, so n2 holds a lease for term 2. n1 is deposed but is not told, and its lease stays.
3. `nodes.write(n2, k1, 2, v)` sends a write, and the register applies it. `highest(k1)` becomes 2, and `applies` receives `applied(n2, k1, 2, v)`.
4. The deposed n1 does `nodes.write(n1, k2, 1, v)`. Its lease still reads `some(1)` and nothing has been written for k2.
5. The register receives it. `highest(k2)` is 0, so `1 + 0 >= 0` holds, and it applies `applied(n1, k2, 1, v)`.

A term 1 write is now applied after a term 2 write, so the guarantee fails. Either the guarantee should be per key, or the register needs a single fence across all keys.

The default derived scope has 1 Node and 1 Key, so it reports "no violation within" for this claim. That result says nothing about the multi-key case.

## Not bugs, but worth noting
- The `tolerance` parameter of `Register` would break `terms-never-go-back` at any value above 0, even with one key. `production` sets it to 0, so I did not count this.
- Other claims in the wider scope were "unknown within" (the search was cut short). In the narrow scopes they read "no violation within", not proved. I make no claim about them.
