# Findings

Checked with `allium-explore spec.allium --libraries libraries --no-cache` (derived scope: 1 Transfer, runs up to 6 steps).

## Bug 1: a transfer is reported complete when it was never credited

**Guarantee broken:** `completed-only-if-credited` (contract `Remittance`): "The sender reports a transfer complete only once the receiving bank has credited it." The ledger verdict is `fails (4 steps)`.

**Cause:** in `Sender`, `on timer.fires`, the branch where `sends(t) < most-sends` is false (retries exhausted) does `step(t) := done`, then `completions.send(completed(t))`, then `escalations.send(unresolved(t))`. The `completed` event is emitted on the give-up path as well as on the ack path. At that point the sender has no evidence that the receiver credited the transfer. The transfer is only unconfirmed, which is why it is escalated.

**Run (the checker's shortest counterexample, 4 steps; the loss and crash budgets are not needed):**
1. `sender.initiate` for t1. This sends `debited(t1,1)` and `credit(t1,0)`, sets the timer, and sets `sends(t1)=1`.
2. `timer.fires`, with `sends(t1)=1 < 3`. The sender resends `credit(t1,0)`, and `sends(t1)` becomes 2.
3. `timer.fires` again. The sender resends, and `sends(t1)` becomes 3.
4. `timer.fires`, with `sends(t1)=3`, so the retries are exhausted. The sender sets `step(t1)=done`, sends `completed(t1)` to `completions`, and sends `unresolved(t1)` to `escalations`.

The receiver never took a step, so `credits` is empty. `completions` holds `completed(t1)`, so the guarantee is violated.

The same run is possible after a lost message: the single allowed loss can drop the instruction or the ack, and the timer then fires to exhaustion.

**Fix direction:** on the give-up path, send only `unresolved(t)` and not `completed(t)`. Alternatively, weaken the guarantee to say that `completed` is not a promise of credit.

## Checked, no bug found

`debited-at-most-once` and `credited-at-most-once` both read "no violation within" the scope. This is not a proof: the tool left proof obligations open for both, and a wider scope such as `--size Transfer=2 --steps 8` was not run.
