# Findings

I found no bugs I am confident of in `spec.allium`.

Each `Charging` guarantee holds in every run I traced:

- **one-fee-per-payment:** `charge` requires `stage(p) == new` and sets `stage(p) := settled` in the same step. A payment is therefore charged at most once.
- **fees-within-cap:** `used(a)` grows by exactly the fee sent. Each fee is limited to `cap - used`, and the guard `cap >= used` keeps that subtraction from underflowing. The total fees for an account therefore never exceed `cap`.
- **domestic and foreign fee limits:** The fee is either the applicable fee or the smaller remaining cap. Neither can exceed the applicable fee.
- **debit-is-cost-and-fee:** The debit amount is `cost(p) + fee(p)`, and the fee event carries the same `fee(p)`.

One thing I noticed and did not report: the debit adds `cost(p)` to the fee even when the payment's currency differs from the account's. The spec has a single `Money` dimension and no conversion, so this is consistent with its own guarantees.
