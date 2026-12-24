# Findings

No bugs found that I am confident of.

`allium-explore spec.allium --size 2 --numbers 3 --steps 6` (2 currencies, 2 accounts, 2 payments, amounts up to 3) found no violation of any of the five `Charging` guarantees. The guarantees are one-fee-per-payment, fees-within-cap, the domestic and foreign fee bounds, and debit-is-cost-and-fee. Every reachable state was explored within the step bound at that size.

Reading the spec agrees with this:
- `charge` fires only while a payment's stage is `new`, so a payment is charged once.
- The `cap >= used` guard keeps `cap - used` from going negative, and the fee is the smaller of the applicable fee and the remaining headroom. That keeps fees within the cap and within the fee for the payment's currency.
- The debit and the fee are sent in the same step, with debit = cost + fee.

Limits of this result: the verdicts are bounded searches, not proofs, because the per-action proof obligations stayed open. I also started a wider run (3 payments, numbers up to 4, 8 steps). It had not finished when I wrote this, so it is not part of the result.
