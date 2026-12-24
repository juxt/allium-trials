# Findings

## Bug: zero-value final instalment (breaks `no-empty-instalment`)

Guarantee: `no-empty-instalment`: every instalment has m > 0. The checker confirms it fails in 2 steps.

Cause: `issue` is enabled when `outstanding(l) >= payment(l)`, so it also fires when they are equal. That leaves `outstanding = 0` and `stage = open`. `issue-last` is then enabled, because `0 <= payment(l)`. It sends `due(l, n, 0)`.

Steps (principal 1, payment 1):
1. `issue(l)` sends `due(l,1,1)`. Outstanding is now 0 and the stage is still open.
2. `issue-last(l)` sends `due(l,2,0)`, an empty instalment, and closes the schedule.

The same two steps also leave the closing count one higher than it needs to be. `closes-at-principal` and `count-matches` still hold, since the extra instalment adds 0.

Fix: make `issue` require `outstanding(l) > payment(l)`. Alternatively, make `issue` close the schedule when it reaches 0.

No other violations were found within the default scope, and a run at `--size 2 --numbers 3` showed none either. That is a bounded search, not a proof.
