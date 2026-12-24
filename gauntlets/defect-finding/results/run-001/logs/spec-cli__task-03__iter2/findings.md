# Findings

No bugs found.

I ran `allium-explore` at the spec's `fast` scope. I also ran it at 2 currencies, 2 accounts, 2 payments, amounts up to 3 and 6 steps. Both runs reported "no violation within" for all five `Charging` guarantees, on both the contract and `production`: one-fee-per-payment, fees-within-cap, the domestic and foreign fee bounds, and debit-is-cost-and-fee. Neither run produced a counterexample.

Reading `Pricing.charge` by hand agrees:
- The `stage(p) == new` guard allows one fee per payment.
- The fee is the smaller of the applicable fee and `cap - used`, and `used` grows by exactly that fee. Fees per account therefore never exceed the cap.
- The debit amount is `cost + fee`, using the same `fee(p)` that is sent as the fee event.

These checks are bounded, not proofs. The proof obligations for the claims remained open.
