# Findings

No bugs found that I am confident of.

I ran `allium-explore spec.allium` at the derived scope, at `--scope thorough`, and at `--size 2 --numbers 4 --steps 8`. Every `Schedules` guarantee came back "no violation within" at each of those scopes. The two queue prefix claims were "proved, assuming ... vacuous: never triggered". None of these is a proof for every size.

At the derived scope, `servicer.issue` was never taken, so that action was not covered there. The wider runs were meant to cover it. I did not confirm that from their output.

I also read the actions by hand:
- `issue` requires outstanding > payment. Its remainder is therefore positive, so a later instalment is never empty.
- `issue-last` requires payment >= outstanding. Its instalment is positive and at most the payment, and it brings the total to exactly the principal.
- `issue-last` sets the stage to closed, so there are no instalments after closing.
- The closing count equals the number of instalments issued.

The spec does not state that the `n` numbering of instalments is unique and consecutive. The spec text and the `count-matches` comment say it should be, but no guarantee checks it, so I did not test it.
