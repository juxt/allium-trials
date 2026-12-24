# Findings

## Bug 1: `b-handles-once` broken (checker: `fails`, 6 steps, run with `--size Notice=2 --steps 8`)

**Guarantee broken:** `b-handles-once` — each notice is handled by subscriber B at most once.

**Cause:** `SubscriberB` deduplicates with a single slot, `last : Notice?`. It only recognises a duplicate if the duplicate is the most recently handled notice. `SubscriberA` keeps a per-notice `done(m)` flag, which is why `a-handles-once` survives the same run. The default 1-notice scope hides this because `last` is enough with one notice.

**Run (Notice n1, n2; no loss or crash needed):**
1. `publisher.publish(n1)`. to-b holds [for-b(n1)].
2. `publisher.publish(n2)`. to-b holds [for-b(n1), for-b(n2)].
3. `timer.fires` for n1 (no ack yet, sends < most-sends). The publisher resends, so to-b holds [for-b(n1), for-b(n2), for-b(n1)].
4. B receives for-b(n1). It handles n1 and sets last = n1.
5. B receives for-b(n2). It handles n2 and sets last = n2.
6. B receives the resent for-b(n1). last is n2, not n1, so B handles n1 again. b-handled now holds handled-b(n1) twice.

**Fix direction:** give B a per-notice `done(m)` flag like A.

## Not found
`complete-only-if-handled-by-both` and `a-handles-once` showed "no violation within" at the scopes I ran. Those are bounded searches, not proofs. The proof obligations the checker left open were not resolved.
