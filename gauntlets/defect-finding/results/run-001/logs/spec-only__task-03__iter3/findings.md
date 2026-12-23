# Findings

No bugs found that I'm confident of.

I checked each guarantee of `Charging` against `Pricing.charge`:

- **one-fee-per-payment**: `charge` requires `stage(p) == new` and sets `stage(p) := settled`. Each payment is charged at most once.
- **fees-within-cap**: `used(a)` is the sum of the fees sent for `a`. The fee is at most `cap - used`, and the guard `cap >= used` keeps that subtraction valid. So `used` never goes above `cap`.
- **domestic and foreign fee limits**: the fee is the smaller of the applicable fee and the remaining cap. The domestic branch is taken when `currency(p) == ccy(from(p))`, and the foreign branch otherwise. This matches the guarantees.
- **debit-is-cost-and-fee**: the debit and the fee are sent in the same step, and the debit amount is `cost + fee`.

One thing I'm not sure about: the debit adds `cost(p)`, which is in the payment's currency, to a fee in the account's currency. The spec declares `Money` as a single dimension and states the guarantee as a plain sum, so I don't count it as a violated guarantee.
