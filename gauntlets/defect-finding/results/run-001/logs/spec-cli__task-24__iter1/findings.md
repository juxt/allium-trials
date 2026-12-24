# Findings

No bugs found.

I read `spec.allium` and ran `allium-explore` at two scopes: 2 loans with numbers up to 3 and 8 steps, then 1 loan with numbers up to 6 and 10 steps. No guarantee had a counterexample at either scope.

These are bounded searches, not proofs. The only claims proved for every size were the queue prefix claims, and those were vacuous.

Reasoning from the spec agrees with the searches:
- `issue` fires only while outstanding > payment. Each of its instalments is the payment, so it is positive and no larger than the payment. It leaves outstanding > 0.
- `issue-last` fires when payment >= outstanding. Its amount is the remaining outstanding, which is positive and no larger than the payment. It sets outstanding to 0 and closes the stage, so it runs at most once per loan.
- The instalments sent for a loan therefore sum to exactly the principal, and the count sent equals `issued`, which is the closing's count. Instalments are numbered from one.
