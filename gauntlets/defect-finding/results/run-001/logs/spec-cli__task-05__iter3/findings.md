# Findings

## Bug: `completed-only-if-credited` is broken by the escalation path

**Guarantee broken:** `completed-only-if-credited`. The sender reports a transfer complete only once the receiving bank has credited it.

**Cause:** In `Sender`, the `timer.fires` handler runs this branch once `sends(t) >= most-sends`:
`step(t) := done; completions.send(completed(t)); escalations.send(unresolved(t))`.
It emits `completed(t)` when it gives up, without any acknowledgement. An unconfirmed transfer is therefore reported as complete, and the receiver may never have credited it. The `completions.send` in this branch should be removed. The escalation alone should signal the give-up.

**Run** (`allium-explore` reports it as the shortest counterexample, 4 steps; 1 transfer, `lossy` world):
1. `sender.initiate`: debits t1, sends `credit(t1, 0)` on `instructions`, arms the timer, and sets step to `waiting` with `sends` = 1.
2. The timer fires. `sends` (1) is less than 3, so the sender resends the instruction and `sends` becomes 2.
3. The timer fires again. The sender resends and `sends` becomes 3.
4. The timer fires a third time. `sends` is no longer less than `most-sends` (3), so the sender emits `completed(t1)` and `unresolved(t1)`.

At no point in this run does the receiver process an instruction, so `credits` stays empty. `completions` contains `completed(t1)` while `credits` has 0 entries for t1, which violates the guarantee.

The checker lists two firing steps that violate the claim. One is the escalation branch above. The other is a resend step that also appears in its "fails under" list. I did not verify that the resend step violates the claim independently of the escalation branch.

The same violation also occurs without any loss. The receiver only needs to be slow, or crashed, for the whole retry window. This is possible because the receiver crash is permanent in the model.

No violation was found for `debited-at-most-once` or `credited-at-most-once` within the default scope. Those results are not proofs.
