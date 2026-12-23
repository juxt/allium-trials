# Findings

## Bug 1: `count-matches` is broken because `issued` is shared by all loans

**Guarantee broken:** `count-matches`. A closed schedule's `count` should equal the number of instalments issued for that loan, numbered from one.

**Cause:** In `Servicer`, `state issued : Natural := 0` is a single counter. It is not keyed by loan, unlike `outstanding(l)` and `stage(l)`. Both `issue` and `issue-last` increment it and use it as the instalment number and as the closing `count`. So numbering and counts run across all loans together.

**Run** (two loans, `l1` and `l2`, each with payment >= principal; the checker found this in 2 steps with `--size 2 --numbers 3`):
1. `issue-last(l1)` sends `due(l1, 1, principal(l1))` and `scheduled(l1, 1)`. This is correct, and `issued` becomes 1.
2. `issue-last(l2)` sends `due(l2, 2, principal(l2))` and `scheduled(l2, 2)`.

`l2` has exactly one instalment, but its closing says `count = 2`. This breaks `count-matches` for `l2`. The instalment number is also 2, not 1, so "numbered from one" fails too.

The same happens with interleaved `issue` actions across loans. The claim fails in both `count-matches` and `servicer.count-matches`.

**Fix:** Key the counter per loan, as `state issued(l : Loan) : Natural := 0`.

## Other claims

With sizes up to 2 loans, numbers up to 3 and 8 steps, the checker found no violation of `never-beyond-principal`, `closes-at-principal`, `no-instalment-above-payment` or `no-empty-instalment`. None of these was proved for every size, so this is not a proof.

I did not report anything else.
