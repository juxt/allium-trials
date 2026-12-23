# Findings

No bugs found. `allium-explore` reports no violation for all ten claims (widened to numbers up to 5, 10 steps, 2 loans). By inspection, `issue` fires only while outstanding > payment, so it leaves a positive balance. `issue-last` fires when payment >= outstanding, emits exactly the remainder (> 0, <= payment), and closes the loan. Totals therefore equal the principal, and the count and numbering stay consistent.

Caveat: the search is bounded and the proofs were not obtained (the proof search found nothing). The conclusion rests on that search and on reading the spec.
