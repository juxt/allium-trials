# Findings

## Bug 1: `b-handles-once` is broken by SubscriberB's one-slot duplicate check

**Guarantee broken:** `Broadcast.b-handles-once`: no notice is handled by subscriber B more than once.

**Cause:** `SubscriberB` remembers only the last notice it handled (`state last : Notice?`). It treats a delivery as a duplicate only if the notice equals `last`. `SubscriberA` keeps `done(m)` per notice, so it has no such gap. With two or more notices in flight, a resend of an earlier notice gets past B's check after a later notice has overwritten `last`.

**Run (`production`, `most-sends := 3`, 2 Notices; found by allium-explore, 6 steps):**
1. `publish(n1)` sends `for-b(n1)` and arms the timer.
2. `publish(n2)` sends `for-b(n2)`. The `to-b` queue now holds `[for-b(n1), for-b(n2)]`.
3. `timer.fires(n1)` runs before any ack arrives. Neither ack has arrived, so the publisher resends. `to-b` now holds `[n1, n2, n1]`.
4. B receives `for-b(n1)`. `last` is `none`, so B handles it and sets `last = n1`. `handled-b(n1)` is emitted.
5. B receives `for-b(n2)`. B handles it and sets `last = n2`.
6. B receives the resent `for-b(n1)`. `last == some(n2)`, so the check fails. B handles `n1` again and emits a second `handled-b(n1)`.

The result is two `handled-b(n1)` events.

**How I checked it:** `allium-explore spec.allium --libraries libraries --size Notice=2 --steps 12 --only b-handles-once` printed `fails 6`.

**Coverage:** The default scope has 1 Notice, so it printed "no violation within" and missed this. The bug only shows with at least 2 Notices.

**Not confirmed either way:** With 2 Notices and 12 steps, `a-handles-once` and `complete-only-if-handled-by-both` came back "unknown within". I did not confirm or refute them.
