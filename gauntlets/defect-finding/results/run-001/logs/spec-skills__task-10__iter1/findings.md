# Findings

## Bug: `b-handles-once` is broken. SubscriberB dedups on only the last notice it handled

**Guarantee broken:** `Broadcast.b-handles-once`. For every notice, `b-handled` holds at most one `handled-b` event.

**Cause:** `SubscriberA` keeps a per-notice `done(m)` flag. `SubscriberB` keeps only `last : Notice?`. A resend for an older notice no longer matches `last` once any other notice has been handled in between. B then handles that notice a second time.

**Run** (2 notices, `most-sends >= 2`; no loss or crash needed). `allium-explore` found it in 6 steps with `--size Notice=2 --steps 8`:
1. `publish(n1)` sends `for-b(n1)` to B.
2. `publish(n2)` sends `for-b(n2)` to B.
3. `timer.fires` for n1. The publisher has not seen an ack, so it resends. `to-b` now holds `[n1, n2, n1]`.
4. B receives `for-b(n1)`. `last` is none, so it handles n1 and sets `last = n1`.
5. B receives `for-b(n2)`. It handles n2 and sets `last = n2`.
6. B receives the resent `for-b(n1)`. `last == some(n2)`, not `some(n1)`, so B handles n1 **again**. `b-handled` now holds `[n1, n2, n1]`.

**Fix:** give B a per-notice `done(m)` flag, as A has.

## Other claims
With the default scope (1 Notice), no violation shows. `complete-only-if-handled-by-both`, `a-handles-once` and `deadlock-free` show no violation within the scopes I ran. These were Notice up to 2, with steps up to 16 in one run and 8 in the other. That is not a proof.
