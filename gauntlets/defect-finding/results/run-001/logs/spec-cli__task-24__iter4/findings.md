# Findings

No bugs found.

I ran `allium-explore spec.allium --size 3 --numbers 4 --steps 8`. It searched 968 instances and found no violation of any of the five guarantees, either on `Book` or on `Servicer`. Two cells were proved for every size, but only under stated assumptions.

I also read the spec by hand.
- `issue` fires only while outstanding > payment. It sends exactly `payment`, so outstanding stays positive.
- `issue-last` fires when payment >= outstanding. It sends the remaining outstanding, which is positive and at most `payment`. It then closes the loan.
- `closings` receives `scheduled(l, issued+1)` in the same step as the final instalment, and `stage` becomes closed so no further instalments follow.

Together these give the five guarantees: never beyond principal, closes at principal, no instalment above payment, no empty instalment, and a count that matches.

The checker flagged one claim as vacuous within the scope. That is a coverage warning, not a violation.
