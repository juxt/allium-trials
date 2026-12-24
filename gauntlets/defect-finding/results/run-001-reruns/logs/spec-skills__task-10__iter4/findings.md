# Findings

## Bug 1: `b-handles-once` is broken. SubscriberB's duplicate check remembers only the last notice.

**Guarantee broken:** `Broadcast.b-handles-once`. A notice is handled by B at most once.

**Cause:** `SubscriberA` keeps `done(m)` for every notice. `SubscriberB` keeps only `last : Notice?`. B treats a `for-b(m)` as a duplicate only if `m` is the most recently handled notice. Once B handles any other notice, it forgets `m`. A resend of `m` is then handled a second time, and a second `handled-b(m)` is emitted.

**Run** (two notices, `production` design, reproduced by the checker):
1. `publish(n1)`. The publisher sends `for-a(n1)` and `for-b(n1)`, sets the stage to open and arms the timer.
2. `publish(n2)`. The same for `n2`.
3. B receives `for-b(n1)`. It sets `last = n1` and emits `handled-b(n1)`.
4. B receives `for-b(n2)`. It sets `last = n2` and emits `handled-b(n2)`.
5. `timer.fires(n1)`. `n1` is still open because B's ack is not yet in. `sends < 3` and neither subscriber has been acked, so the publisher resends `for-b(n1)`. No loss is needed. The timer may fire at any time.
6. B receives the resent `for-b(n1)`. `last == some(n1)` is false, so B emits `handled-b(n1)` again.

`b-handled` now holds two events for `n1`, so `count <= 1` fails.

**Checker output:** `allium-explore spec.allium --libraries libraries --size Notice=2 --steps 8 --only b-handles-once` printed `fails 6 steps`. I took the step sequence above from the checker's "fails under" line and my own reading of the spec. I did not read the full counterexample listing.

**Scope:** The default scope (1 Notice) printed "no violation within" for this claim. The bug only appears with 2 or more notices.

**Suggested fix:** Give B per-notice state like A, `done(m) : Boolean`.

## Not reported
- The checker printed no counterexample for `a-handles-once` or `complete-only-if-handled-by-both` within the scopes I ran. In the 2-Notice, 8-step run both read "unknown within" and were never exercised, so that run says nothing about them. These are not proofs.
- I did not settle `deadlock-free`. In the 2-Notice run it printed "unknown within".
