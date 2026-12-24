# Findings

No bugs found that I am confident of.

Checks run with `allium-explore spec.allium`:
- Default derived scope (1 Loan, 1 Repayment, numbers up to 1, 6 steps): all ten claims `no violation within`. `allocations.received-is-a-prefix-of-sent` is `proved, assuming, vacuous: never triggered`.
- Wider scope (`--size Loan=1 --size Repayment=2 --numbers 3 --steps 4`): same verdicts.

These are bounded searches, not proofs. The checker found no proof for any of the five guarantees (for example, "not proved (116 obligation(s))"). I also read `apply` by hand and found no run that breaks a guarantee. That reading is mine, not the tool's.
