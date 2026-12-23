# Findings

## Bug 1: sequence numbers are shared by concurrent transfers, so a transfer is completed without being credited

**Guarantee broken:** `completed-only-if-credited` (a completion for `t` requires at least one credit for `t`).

**Cause:** `Sender.next-seq` is a single counter. It only advances in the `acks.receive` handler, when a transfer is acked. `initiate` stamps each new transfer with the current `next-seq` without advancing it. `Receiver` dedups on `seen(s)`, keyed by seq alone and not by (transfer, seq). Two transfers initiated before the first ack therefore get the same seq.

**Run** (2 transfers, no loss and no crashes needed):
1. `sender.initiate` for t1 sends `credit(t1, 0)`, and sets `seq-of(t1) = 0`.
2. `sender.initiate` for t2 sends `credit(t2, 0)`, because `next-seq` is still 0.
3. The receiver handles `credit(t1, 0)`. `seen(0)` is false, so it sets `seen(0)`, sends `credited(t1)` and acks t1.
4. The receiver handles `credit(t2, 0)`. `seen(0)` is true, so it sends `acked(t2, 0)` and no credit.
5. The sender handles `acked(t2, 0)`. t2 is waiting, so it sends `completed(t2)`.
6. t2 is completed with zero credits. The checker reports `fails` with a counterexample of 6 steps.

I found this with `allium-explore spec.allium --libraries libraries --size Transfer=2 --steps 10 --only completed-only-if-credited`.

**Consequences:** In the same way, `Transfer` 2 is never credited, so the customer is debited and never paid. Escalation does not trigger either, because the transfer is marked done.

**Scope note:** The default scope (1 Transfer) reports only `no violation within` for this claim. The bug appears only with at least 2 transfers. Each of the claims `debited-at-most-once` and `credited-at-most-once` also got `no violation within` at that scope. Neither is proved.

**Not checked:** I did not search for other bugs at wider scopes, so I make no claim about them.
