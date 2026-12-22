# Findings

No bugs found that I am confident of.

## What I ran
- `allium-explore spec.allium` at the default scope.
- `allium-explore spec.allium --size 2 --numbers 3 --steps 6`.
- `allium-explore --reads-after-writes spec.allium`.
- A further run with `--numbers 4 --steps 8` did not finish within the time available, and I did not use it.

## Results
- The checker reported no counterexample for any of the five `Charging` guarantees. These are `one-fee-per-payment`, `fees-within-cap`, both fee-ceiling guarantees, and `debit-is-cost-and-fee`.
- The runs were cut short by the search limits. Those guarantees are therefore "no violation found within the scope" and not proved for every size.
- My reading of `Pricing.charge` also finds no violating run.
  - Each payment is charged once, because `stage` moves from `new` to `settled`.
  - The fee is the smaller of the applicable fee and `cap - used`, so an account's total never exceeds its cap.
  - The debit is `cost + fee`, which matches the fee event.
- The foreign-currency arms of `charge` were never exercised at the default scope. That is a coverage gap in the search, not a bug I can show.
- `--reads-after-writes` notes that `fee(p)` is read after being set within the same step. I take this to be sequential semantics and not a defect, and I have no run that shows otherwise.
- `given home` is declared and never used. This is a cosmetic issue only.
