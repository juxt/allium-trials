# Findings

## Bug 1: `b-handles-once` is violated (SubscriberB deduplicates with only the last notice)

**Guarantee broken:** `Broadcast.b-handles-once`: each notice is handled by subscriber B at most once.

**Cause:** `SubscriberA` records `done(m)` for every notice. `SubscriberB` keeps only `last : Notice?`. B treats a resent `for-b(m)` as a duplicate only if `m` is the most recent notice it handled. If B has handled another notice since, the resend looks new and B handles it again.

**Run** (reproduced with `allium-explore spec.allium --libraries libraries --size Notice=2 --steps 14`; the checker found it in 6 steps. Links lose nothing in this run.):
1. `publish(n1)`: `for-b(n1)` is queued to B and the timer is set.
2. `publish(n2)`: `for-b(n2)` is queued to B.
3. `timer.fires(n1)`: n1 has not been acknowledged, so the publisher resends `for-b(n1)`. B's inbox is now `[for-b(n1), for-b(n2), for-b(n1)]`.
4. B receives `for-b(n1)`: `last` becomes `n1`, and it emits `handled-b(n1)`.
5. B receives `for-b(n2)`: `last` becomes `n2`, and it emits `handled-b(n2)`.
6. B receives the resent `for-b(n1)`: `last` is `n2`, not `n1`, so B emits `handled-b(n1)` a second time.

Notice n1 is now handled twice by B.

**Fix:** have B keep a per-notice `done(m)` flag, as A does.

## Not reported
At the default scope (one Notice) the checker finds no violation. At two notices the other claims, `complete-only-if-handled-by-both` and `a-handles-once`, show no violation within 14 steps. That is not a proof.
