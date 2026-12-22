# Findings

No bugs found that I am confident of.

I checked the three `Remittance` guarantees (`debited-at-most-once`, `credited-at-most-once` and `completed-only-if-credited`) with `allium-explore`. I used up to 2 Transfers and runs of 14 steps, then of 20 steps. The search found no counterexample in either run. These are bounded results, not proofs. The tool left the proof obligations for the three guarantees open.

I also reasoned through the spec by hand:
- `initiate` is guarded by `step == idle`, and the journal write is atomic, so each transfer is debited once.
- The receiver dedups on `seq`. `next-seq` is durable and increments, so each transfer gets a unique `seq`, and a retransmission reuses the same `seq`. Each transfer is credited once.
- An ack is only sent after the credit happens or after `seen(s)` is already true, so a completion implies a credit.

**Liveness only, not a stated guarantee:** `scratch` is volatile `Memory`, which the sender uses for `seq-of`. If `seq-of` is lost (the Memory's own `process-restarts`, or a sender restart), a timer firing finds `seq-of(t)` is `none`. The sender then does nothing and never re-arms the timer, so the transfer stays `waiting`, with no completion and no escalation. No guarantee of the spec covers this.
