# Findings

No bugs found that I'm confident of.

I checked each `Charging` guarantee against the `Pricing.charge` action:

- **one-fee-per-payment:** `charge` requires `stage(p) == new` and sets `stage(p) := settled`, so each payment is charged at most once.
- **fees-within-cap:** `charge` only runs when `cap >= used`. The fee is `min(applicable fee, cap - used)`, and `used` grows by exactly that fee. The total therefore never exceeds `cap`.
- **domestic/foreign fee limits:** the fee is never more than the matching per-account fee for its currency case.
- **debit-is-cost-and-fee:** the debit amount is `cost(p) + fee(p)`, and the fee event carries `fee(p)`. The two are sent in the same step with the same value.

One thing I couldn't settle is whether `fee(p) := ...` is visible to the later reads of `fee(p)` in the same action. If assignments were simultaneous, `fee(p)` would read as 0 everywhere in that action. Then every fee would be 0 and every guarantee would still hold. So it doesn't produce a violation under either reading.
