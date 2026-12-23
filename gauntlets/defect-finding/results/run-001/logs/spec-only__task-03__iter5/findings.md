# Findings

I found no bugs in `spec.allium` that I am confident of.

Each `Charging` guarantee holds for every run of `Pricing.charge`:

- **one-fee-per-payment:** `charge` requires `stage(p) == new` and sets `stage(p) := settled` in the same step. Each payment is charged at most once.
- **fees-within-cap:** the fee is `min(applicable fee, cap - used)`, and `used(a)` grows by exactly that fee. The `cap >= used` guard keeps the Natural subtraction safe. `used(a)` therefore always equals `fees-paid(fees, a)` and never exceeds `cap(a)`.
- **domestic/foreign fee limits:** the currency branch is the same test the guarantees use, `currency(p) == ccy(from(p))`. The fee never exceeds the matching fee.
- **debit-is-cost-and-fee:** the debit amount is `cost(p) + fee(p)`, and the fee event carries the same `fee(p)`.
