# Findings

No confirmed bugs: I found no run that breaks a stated guarantee.

`allium-explore` was run at the `fast` and `thorough` scopes. I also ran it with `--steps 16 --size 2 --numbers 2`. No claim had a counterexample:
- `debited-at-most-once`, `credited-at-most-once` and `completed-only-if-credited`: no violation within the scope. This is a bounded search, not a proof.
- `deadlock-free`: no violation within the scope.
- The three `*.received-is-a-prefix-of-sent` claims were proved, but vacuously, because nothing in the scope triggers them.

## Observation (not a stated guarantee, so not reported as a bug)
The header comment says the sender "escalates a transfer it cannot confirm". This is not a formal guarantee, and it can fail:
1. `initiate` runs for t, so `step(t)` is `waiting` and the timer is armed.
2. `sender-machine` crashes. `seq-of` is in `scratch` (Memory) and is reset to `none`. The timer's armed state is lost.
3. If the sender restarts, `step(t)` is still `waiting` (it is in the journal). The timer never fires again, and the `seq-of == none` branch does nothing and doesn't re-arm the timer, so the transfer is never completed or escalated.

Keeping `seq-of` in the journal, or re-arming the timer on recovery, would fix this. The spec has no liveness claim for it, so the checker reports nothing.
