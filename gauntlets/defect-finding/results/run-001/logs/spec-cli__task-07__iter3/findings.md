# Findings

## Bug: `count-matches` is violated by `issue-last` (off-by-one closing count)

**Guarantee broken:** `count-matches` — a closed schedule's count equals the number of instalments issued for the loan.

**Cause:** In `Servicer.issue-last`, `closings.send(scheduled(l, issued(l)))` is evaluated before `issued(l) := issued(l) + 1`. It therefore reports the count before the final instalment. The final instalment is sent in the same step, so the real count is one higher.

**Reproduction (1 step):**
1. Take a loan with principal 1 and payment 1. Any loan whose principal is at most its payment gives the same result.
2. Fire `issue-last` for the loan. `outstanding(l) = 1 <= payment(l)`, so the guard holds.
3. The step sends `scheduled(l, 0)` on `closings` and `due(l, 1, 1)` on `instalments`.
4. `instalments-of(instalments, l) |> count` is 1, but `c.count` is 0, so the guarantee fails.

For a longer schedule, the closing reports k when k+1 instalments were issued.

`allium-explore spec.allium` confirms this with a 1-step counterexample, for both `count-matches` and `servicer.count-matches`.

**Fix:** Send the closing after the increment, or send `issued(l) + 1`.

## Other claims
`never-beyond-principal`, `closes-at-principal`, `no-instalment-above-payment` and `no-empty-instalment` showed no violation. I searched up to size 2, numbers up to 3 and 8 steps. This is not a proof.
