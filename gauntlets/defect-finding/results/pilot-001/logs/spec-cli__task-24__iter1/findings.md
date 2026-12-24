# Findings

No bugs found.

I checked `spec.allium` with `allium-explore`, once at the default scope and once at `--size 2 --numbers 3 --steps 10`. No claim was violated in either run. The 10 claims were explored within those scopes, not proved for every size. The two queue prefix claims were proved, but nothing in scope triggered them.

I also read the actions by hand:
- `issue` fires only while `outstanding > payment`. It sends exactly `payment`, which is positive and not above `payment`, and leaves a positive remainder.
- `issue-last` fires when `payment >= outstanding`. It sends the remaining `outstanding`, which is positive, no larger than `payment`, and brings the total to exactly the principal.
- `issue-last` closes the loan and sets the count to `issued + 1`. That equals the number of instalments sent, so `count-matches` holds.
- A closed loan issues nothing more.

The spec makes no liveness claim, so a loan that never closes is not a violation.
