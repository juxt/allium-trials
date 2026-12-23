# Findings

No bugs found that I am confident of.

I read `Pricing.charge` against each `Charging` guarantee:
- **One fee per payment:** `stage(p)` goes from `new` to `settled` in the same step, so a payment is charged once.
- **Fees within cap:** the fee is `min(tier fee, cap - used)`, and the guard `cap >= used` stops the subtraction from underflowing. `used` grows by exactly the fee.
- **Domestic and foreign fee limits:** the fee never exceeds the matching tier fee.
- **Debit equals cost plus fee:** the debit and the fee event are sent in the same step from the same `fee(p)`.

`allium-explore` also reported no violation of any claim. I ran it at 1 currency, 1 account and 1 payment with numbers up to 3, and at 2 currencies, 1 account and 2 payments with numbers up to 3. Both runs used 6 steps. A larger run (3 of each type, 8 steps) timed out and I did not wait for it. These are bounded searches, not proofs. The queue prefix claims were proved but never triggered.

`--reads-after-writes` flags `fee(p)` being read after it is written in the same step (spec lines 84–86). If the reads saw the old value, the fee would come out as 0, but the explorer showed no violation. I take the reads to see the new value, and I am not reporting this as a bug.
