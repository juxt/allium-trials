# Findings

No bugs found. I read the spec and ran `allium-explore` with up to 3 loans, numbers up to 4 and runs up to 8 steps. All five guarantees held, with no counterexample. The guarantees are `never-beyond-principal`, `closes-at-principal`, `no-instalment-above-payment`, `no-empty-instalment` and `count-matches`.

Why the design holds:
- `issue` fires only while the outstanding amount is strictly greater than the payment. So it never overshoots, and the remainder stays positive.
- `issue-last` fires when the payment is at least the outstanding amount. Its instalment is the remainder, which is positive and at most the payment. It then sets the outstanding amount to 0 and closes the loan.
- The closing count equals the number of instalments issued.

The search is bounded, so this is not a proof for every size. Only the guarantees' non-vacuity check came back vacuous, which says nothing against them.
