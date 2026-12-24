# Findings

No bugs found that I am confident of.

Checked with `allium-explore spec.allium --libraries libraries`, at the default scope and at `--size 2 --numbers 2 --steps 10`. The only claim configuration is `production`, which uses tolerance 0, at most 1 loss on each link, and at most 1 crash on each machine.

- `one-holder-per-term` and `terms-never-go-back`: no violation within scope. Neither is proved for every size. The proof attempts left open the obligations on `hand-over` and on the register's receive step.
- Queue laws: the `grants` law has no violation within scope. The `applies` law is proved, though it was never triggered in the scope.
- Deadlock: no violation within scope.
- A larger run (`--size 3 --numbers 3 --steps 12`) timed out and printed nothing, so it settled nothing.

I also read the spec against the guarantees by hand:

- A coordinator crash is permanent. `Coordinator`, `cache` and `terms` use `fails-with` but not `recovers-with`, so the reset of `holder` never matters.
- Likewise `fence` is never reset by a register crash.
- A stale node's write with an older term is refused (`t + 0 >= highest` fails), and the register's `highest` only rises.

The guarantees hold in every run the checker explored. This is evidence within a bounded scope, not a proof. Something might break only with a deeper run, more nodes, or a recovery model the spec doesn't include. A different tolerance would also change the picture (the spec only instantiates `tolerance := 0`).
