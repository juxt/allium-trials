# Findings

No bugs found that I am confident of.

Checked: `debited-at-most-once`, `credited-at-most-once` and `completed-only-if-credited`. I ran `allium-explore` at the default scope. I also ran it at larger scopes: Transfer size 2, up to 16 steps, numbers up to 3. No claim was violated. The three prefix claims were proved, but vacuously, because nothing in the scope triggered them. Deadlock-free also showed no violation. All of these are "no violation within scope", not proofs for every size.

Reading the spec by hand, I found no run that breaks them:
- `initiate` is guarded by a journalled `step == idle`, so each transfer is debited once.
- The receiver dedupes on a journalled, unique sequence number, so each transfer is credited once.
- Acks are sent only after the credit, so completion implies a credit.

Observation, not a broken guarantee: `seq-of` lives in `Memory` (`scratch`), so a sender crash loses it. A timer firing after that does nothing (`none -> ()`), and the transfer would never be retried or escalated. In the checked model a crashed component is never restarted, so this cannot be reached. The spec does not state a liveness guarantee that it would break.
