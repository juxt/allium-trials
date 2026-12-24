# Findings

## 1. `count-matches` is broken: `issued` is one counter shared by all loans

**Guarantee broken:** `count-matches`. The contract says a closed schedule's count is the number of instalments
issued for that loan, numbered from one. The same run also breaks `servicer.count-matches`.

**Cause:** `Servicer` declares `state issued : Natural := 0` with no loan key. `issue` and `issue-last` both do
`issued := issued + 1`, so every loan draws from the same counter. Two things go wrong:
- Instalment numbers and the closing's `count` carry on from other loans' instalments.
- The closing count is therefore not the number of instalments issued for this loan.

The fix is to key it per loan, as `outstanding(l)` and `stage(l)` already are: `state issued(l : Loan) : Natural := 0`.

**Run:** two loans, l1 and l2, each with principal 1 and payment 1.
1. `issue-last(l1)` sends `due(l1, 1, 1)` and `scheduled(l1, 1)`. This is fine.
2. `issue-last(l2)` sends `due(l2, 2, 1)` and `scheduled(l2, 2)`. The count for l2 is 2, but only one instalment was issued for l2.

`count-matches` then requires `count(instalments-of(l2)) == 2`, and the actual count is 1.

**Checker output:** with `allium-explore spec.allium --size Loan=2 --numbers 3 --steps 6`, `count-matches` and
`servicer.count-matches` both print `fails (2 steps)`, with this counterexample.

The default scope has one Loan, so the default run misses this and prints `no violation within`.

## Not found
Within the scope I ran (2 loans, numbers up to 3, 6 steps), the checker printed `no violation within` for
`never-beyond-principal`, `closes-at-principal`, `no-instalment-above-payment` and `no-empty-instalment`.
That is not a proof. The checker could not prove any of them for every size.
I did not run a wider scope than that.
