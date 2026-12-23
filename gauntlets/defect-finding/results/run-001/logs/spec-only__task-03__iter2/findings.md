# Findings

No bugs found that I'm confident of.

I checked each guarantee in `Charging` against the `Pricing.charge` action:

- **one-fee-per-payment:** `charge` only fires while `stage(p) == new` and sets `stage(p) := settled`, so each payment is charged at most once.
- **fees-within-cap:** `used(a)` starts at 0 and the fee is `min(applicable fee, cap - used)`. This keeps `used <= cap`, and `used` equals `fees-paid` for the account.
- **domestic and foreign fee limits:** the currency match selects the matching fee and caps it by the remaining allowance.
- **debit-is-cost-and-fee:** the debit amount is `cost(p) + fee(p)`, and the same `fee(p)` is sent in the `Fee` event.

One thing I could not settle is whether `used(from(p)) + fee(p)` on line 84 sees the `fee(p)` assigned just above it. If a reader took it as the pre-state value of 0, `used` would never grow and the cap guarantee would fail. I treated the assignments as sequential, which is the natural reading, so I have not reported it as a bug.
