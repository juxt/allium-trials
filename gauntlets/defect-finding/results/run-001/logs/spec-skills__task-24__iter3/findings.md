# Findings

No bugs found.

I ran `allium-explore` on `spec.allium`. The default scope, `--scope thorough`, and `--size 2 --numbers 4 --steps 8` all gave "no violation within" for all ten guarantee claims. The only proofs were the two queue prefix claims, which are vacuous. This is a bounded search, not a proof for every size.

I also checked the logic by hand:
- `issue` fires only while `outstanding > payment`, so it emits `payment` (positive and at most `payment`). That leaves `outstanding` positive.
- `issue-last` fires when `payment >= outstanding`. It emits the remaining `outstanding`, which is positive and at most `payment`. It also sets the stage to closed and sets `outstanding` to 0, so the total equals the principal.
- The closing's count is `issued + 1`, which equals the number of instalments sent for that loan.
- No further instalments are issued once a loan is closed.
- When `outstanding == payment`, `issue` is excluded and `issue-last` emits the whole remainder, so `payment` is never exceeded.
