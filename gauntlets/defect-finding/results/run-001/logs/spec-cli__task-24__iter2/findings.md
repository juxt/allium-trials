# Findings

No bugs found. I checked all five `Schedules` guarantees (never-beyond-principal, closes-at-principal, no-instalment-above-payment, no-empty-instalment, count-matches), on both `Book` and `Servicer`, with `allium-explore`. I ran two scopes: 2 loans, numbers up to 3, 8 steps; and 3 loans, numbers up to 5, 12 steps. Neither found a violation.

At the first scope every reachable state was explored, so longer runs at those sizes find nothing new. These are bounded results, not proofs for every size. The two queue prefix claims are vacuous. The `issue` and `issue-last` guards split cleanly on `outstanding > payment` versus `payment >= outstanding`. Outstanding stays positive while a loan is open.
