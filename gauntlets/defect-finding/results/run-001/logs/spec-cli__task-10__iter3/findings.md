# Findings

## Bug: `b-handles-once` is broken (SubscriberB deduplicates only against the last notice)

**Guarantee broken:** `Broadcast.b-handles-once`. Each notice is handled by B at most once.

**Cause:** `SubscriberA` keeps `done(m)` for every notice. `SubscriberB` keeps only `last : Notice?`. It treats `for-b(m)` as a duplicate only if `m` is the most recently handled notice. If another notice is handled in between, a resend of the earlier notice looks new and is handled again.

**Counterexample.** `allium-explore` reports it in 6 steps, with no message loss and no crash:
1. `publisher.publish` for n1. This sends `for-a(n1)` and `for-b(n1)` and arms the timer.
2. `publisher.publish` for n2. `to-b` now holds `for-b(n1), for-b(n2)`.
3. `timer.fires(n1)`. Neither ack has arrived, so `sends(n1) < most-sends` and the publisher resends. `to-b` holds `for-b(n1), for-b(n2), for-b(n1)`.
4. B receives `for-b(n1)`. `last` is none, so B handles n1 and sets `last = n1`.
5. B receives `for-b(n2)`. B handles n2 and sets `last = n2`.
6. B receives `for-b(n1)`. `last` is `n2`, not `n1`, so B handles n1 a second time and sends `handled-b(n1)` again.

`b-handled.sent` then holds two `handled-b(n1)` events.

**Fix:** have B keep a per-notice `done(m)` set, as A does.

## Other claims
`complete-only-if-handled-by-both`, `a-handles-once` and `deadlock-free` show no violation within the scope (2 Notice, 14 steps). They are not proved for every size.
