# Findings

I found no bugs in `spec.allium` that I am confident of.

I checked each guarantee in `Charging` against the `Pricing.charge` action:

- **one-fee-per-payment:** `charge` only runs when `stage(p) == new`. It sets `stage(p) := settled` in the same step as it sends the fee, so a payment gets at most one fee.
- **fees-within-cap:** `used(a)` is the running total of the fees sent for account `a`. The fee is `min(applicable fee, cap - used)`. So `used` never goes above `cap`, and the subtraction never underflows.
- **domestic-pays-at-most-domestic-fee and foreign-pays-at-most-foreign-fee:** the fee is either the matching fee or the smaller remainder under the cap. It is never more than the matching fee.
- **debit-is-cost-and-fee:** the debit and the fee are sent together, and both use the same `fee(p)`. The debit amount is `cost(p) + fee(p)`.

One thing I looked at and did not report: `debit-is-cost-and-fee` adds `cost(p)` to the fee, but the cost is in the payment's currency and the fee is in the account's currency. For foreign payments this could be mixing currencies. The spec states that sum as the required guarantee, and it models no currency conversion. That makes it a modelling question and not a run that breaks a stated guarantee.
