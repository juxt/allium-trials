# Findings

I found no bugs I am confident of in `spec.allium`.

I checked the three `Remittance` guarantees against the `production` configuration: `lossy(ideal)`, which allows at most one lost message per link and at most one crash per machine, with `most-sends := 2`.

- **debited-at-most-once**
  - `initiate` fires only when `step(t) == idle`.
  - It sets `step(t) := waiting` in the same action.
  - `step(t)` is held in the transactional journal, so it survives a crash.
- **credited-at-most-once**
  - The Receiver dedups on `seen(s)`, which is held in the transactional ledger.
  - `seq` comes from the journaled `next-seq`, so each transfer gets a unique `seq`.
  - Each transfer is initiated once, so a transfer has one `seq`.
  - Retries reuse that `seq`, so a retry or duplicate delivery hits `seen` and only re-acks.
- **completed-only-if-credited**
  - A completion is sent only on an `acked(t, _)` received while the transfer is `waiting`.
  - Acks are sent only by the Receiver, in the same action as the credit or after `seen` is already true. In the second case the credit was sent earlier.
  - A late ack after escalation (`step == done`) is ignored, and a timer firing after cancel is ignored because `step` is no longer `waiting`.

Things I noticed that are not broken guarantees:

- Neither component is placed with `recovers-with`, so a crashed Sender or Receiver never restarts.
- Because of that, the `Sender` keeping `seq-of` in volatile `scratch` can't cause a lost retry. If recovery were added, a restarted Sender would find `seq-of(t) = none`. The timer handler would then do nothing for a `waiting` transfer: no retry and no escalation. This is a liveness gap and breaks none of the three stated guarantees.
