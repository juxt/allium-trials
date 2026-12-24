# Findings

## Bug: `count-matches` broken because `issued` is a single global counter

**Guarantee broken:** `count-matches` (and `servicer.count-matches`): a closed schedule's count equals the number of instalments issued for that loan, numbered from one.

**Cause:** `state issued : Natural := 0` in `Servicer` is not keyed by loan, unlike `outstanding(l)` and `stage(l)`. Every `issue` and `issue-last` increments it for all loans, so instalment numbers and the closing `count` come from a counter shared across loans.

**Run (checker: `fails (2 steps)` at `--size Loan=2 --numbers 3 --steps 8`; the default scope of 1 loan reports "no violation within" and misses it):**
1. Take loans l1 and l2, each with payment >= principal. Run `issue-last(l1)`. It sends `due(l1, 1, …)` and `scheduled(l1, 1)`, and `issued` becomes 1.
2. Run `issue-last(l2)`. It sends `due(l2, 2, …)` and `scheduled(l2, 2)`.
3. For l2, `instalments-of(instalments, l2) |> count` is 1, but the closing's `count` is 2. `count-matches` fails.

The instalment numbering is also wrong: l2's first instalment is numbered 2.

**Fix:** key it per loan, as `issued(l : Loan) : Natural := 0`.

## Checked, no violation found
`never-beyond-principal`, `closes-at-principal`, `no-instalment-above-payment` and `no-empty-instalment` showed "no violation within" at 2 loans, numbers up to 3 and 8 steps. These are search results, not proofs. The checker could not prove them (open obligations).
