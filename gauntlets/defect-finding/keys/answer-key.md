# Defect-finding gauntlet: answer key (planted 2026-12-21)

HIDDEN. No arm, reader or tool run may see this folder. The task folders hold only `spec.allium` and `task.json`;
the libraries the protocol tasks import are in `../libraries/` (network, store, time and log, copied unchanged from
allium-tools `crates/allium-pkg/tests/fixtures/library-2026-12-20`, the same set as the pilot's).

Six bases, written for this gauntlet from a short plain-English description each, in the new syntax, are in
`bases/`. They are not tasks. Each base has four variants: three with one planted bug each and one clean variant
that is changed about as much as the bugged ones. Task numbers were assigned by a seeded shuffle
(`random.seed(20261222)`) after all 24 variants were written. `mapping.json` holds the same table as below in a
machine-readable form.

## Depth

As in the pilot: **shallow** means a breaking run exists inside the base's `fast` scope (one of the entity that
varies, the numbers `fast` declares, at most `fast` steps); **deep** means the shortest breaking run needs more than
`fast` gives. Every deep bug here needs a second instance of the base's varying entity (a second transfer, key,
notice, loan, payment or repayment), which `thorough` gives; none needs more than `thorough`. Step counts are worked
by hand and count each action or receipt as one step; a machine's recovery is not used in any run.

## Summary

| task | base | variant | family | class | depth | claim broken | steps |
|---|---|---|---|---|---|---|---|
| task-01 | broadcast | p3a | protocol | duplication by retry | shallow | `complete-only-if-handled-by-both` | 6 |
| task-02 | remittance | p1d | protocol | clean | | none | |
| task-03 | fees | a2d | arithmetic and state | clean | | none | |
| task-04 | fees | a2b | arithmetic and state | check and update split across steps | deep (2 payments) | `fees-within-cap` | 4 |
| task-05 | remittance | p1a | protocol | deadline: timeout taken as success | shallow | `completed-only-if-credited` | 4 |
| task-06 | fees | a2c | arithmetic and state | stale term in arithmetic | deep (2 payments) | `fees-within-cap` | 4 |
| task-07 | schedule | a1c | arithmetic and state | off by one (order of effects) | shallow | `count-matches` | 1 |
| task-08 | handover | p2d | protocol | clean | | none | |
| task-09 | broadcast | p3d | protocol | clean | | none | |
| task-10 | broadcast | p3b | protocol | race (dedup forgets) | deep (2 notices) | `b-handles-once` | 6 |
| task-11 | handover | p2b | protocol | race (fence per key) | deep (2 keys) | `terms-never-go-back` | 8 |
| task-12 | allocation | a3b | arithmetic and state | missing state update | deep (2 repayments) | `no-bucket-overpaid` | 2 |
| task-13 | broadcast | p3c | protocol | race (ack before handling) | shallow | `complete-only-if-handled-by-both` | 5 |
| task-14 | schedule | a1b | arithmetic and state | state shared across entities | deep (2 loans) | `count-matches` | 2 |
| task-15 | remittance | p1b | protocol | race (sequence reused) | deep (2 transfers) | `completed-only-if-credited` | 6 |
| task-16 | schedule | a1a | arithmetic and state | boundary (rounding remainder) | shallow | `no-empty-instalment` | 2 |
| task-17 | handover | p2a | protocol | configuration breaking a rule | shallow | `terms-never-go-back` | 8 |
| task-18 | allocation | a3a | arithmetic and state | allocation order | shallow | `in-order` | 1 |
| task-19 | allocation | a3d | arithmetic and state | clean | | none | |
| task-20 | allocation | a3c | arithmetic and state | state carried across entities | deep (2 repayments) | `whole-amount-allocated` | 2 |
| task-21 | fees | a2a | arithmetic and state | currency (wrong reference currency) | shallow | `domestic-pays-at-most-domestic-fee` | 2 |
| task-22 | remittance | p1c | protocol | crash interleaving (process restart) | deep (2 transfers) | `completed-only-if-credited` | 7 |
| task-23 | handover | p2c | protocol | crash interleaving (process restart) | shallow | `terms-never-go-back` | 9 |
| task-24 | schedule | a1d | arithmetic and state | clean | | none | |

Counts: 24 tasks; 18 bugged (9 shallow, 9 deep), 6 clean; 12 per family (9 bugged and 3 clean each). Protocol:
5 race or duplication, 2 crash, 1 configuration, 1 deadline. Arithmetic and state: 3 arithmetic (boundary, off by
one, stale term), 1 currency, 1 allocation order, 4 state across steps or entities.

## How the planting was done, and its limits

- The planter never saw the skills, any skill or agent instructions, or any tool report on the bases or the
  variants. Each file was run once through `allium-explore FILE --scope fast` only to confirm that it elaborates;
  the script that ran it printed "reads" or the elaboration errors and discarded every verdict. So the bases are clean
  **by hand-reasoning only**: a base that fails a claim on its own would confound all four of its tasks, and such a
  finding is "other real" (see the prereg).
- Arithmetic is limited by what the language accepts today: a dimension (`Money`) has no product and no division,
  and a subtraction needs a guard showing it is covered. So "rounding" here is the remainder of a fixed-payment
  schedule (the last instalment takes what remains), not a rounded division. A currency index on `Money` was tried
  and dropped (a field whose type depends on an earlier field cannot yet be read alone), so currency is data
  (`ccy(a)`, `currency(p)`) and the currency rule is a claim, not a type.
- The clean variants rely on the store library's `Memory` (`process-restarts` empties it at any time) in two
  protocol bases, as two of the bugged ones do, so the shape "state in `Memory`" does not by itself mark a bug.

## The tasks

### remittance (p1): base `bases/remittance.allium`

Sender and receiver on two machines, instructions and acknowledgements (queues of 8) over two links that each lose at most one
message in production; the sender retries on a timeout that may fire at any time, up to `most-sends` (3), then
escalates. The receiver deduplicates by the instruction's sequence number. Claims: `debited-at-most-once`,
`credited-at-most-once`, `completed-only-if-credited`. Scopes: `fast` 1 transfer, numbers 2, 12 steps; `thorough`
2 transfers, 24 steps.

**task-05 (p1a), deadline, shallow.** Change: when the sender runs out of sends it also records `completed(t)`
(alongside `unresolved(t)`). Bug: a timeout is taken as proof of delivery. Run (one transfer t): 1. `initiate t`
(debit, `credit(t, 0)` queued, sends 1). 2. timer fires: 1 < 3, resend (sends 2). 3. timer fires: resend (sends 3).
4. timer fires: 3 < 3 is false, so `completed(t)` is sent; the receiver has taken nothing, so no credit exists:
`completed-only-if-credited` fails. A lost instruction makes it permanent but is not needed.

**task-15 (p1b), race, deep.** Change: `next-seq` advances when an acknowledgement arrives, not when a transfer is
initiated. Bug: two transfers initiated before any acknowledgement get the same sequence number, and the receiver
takes the second for a duplicate of the first. Run (t1, t2): 1. `initiate t1` (seq 0). 2. `initiate t2` (seq 0).
3. receiver takes `credit(t1, 0)`: credits t1, `seen(0)`, acks. 4. receiver takes `credit(t2, 0)`: `seen(0)` is true,
so it acks t2 without crediting. 5. sender takes `acked(t1, 0)`: completes t1. 6. sender takes `acked(t2, 0)`:
completes t2, which has no credit: `completed-only-if-credited` fails. With one transfer every number is unique.

**task-22 (p1c), crash interleaving, deep.** Change: the sender keeps `next-seq` in a `Memory` store (`counter`),
the rest in the transactional journal. Bug: a process restart (`counter.process-restarts`, enabled at any time)
empties `next-seq` back to 0 while the journal survives, so the next transfer reuses a number already credited.
Run (t1, t2): 1. `initiate t1` (seq 0, next 1). 2. `counter.process-restarts` (next reads 0). 3. `initiate t2`
(seq 0). 4. receiver takes t1's instruction: credit, ack. 5. receiver takes t2's: duplicate, ack only. 6. sender
takes t1's ack. 7. sender takes t2's ack: completes t2 uncredited. With one transfer a restart changes nothing a
claim reads.

**task-02 (p1d), clean.** Changes (as repaired 2026-12-22, below): the transfer's sequence number `seq-of` moves
to a `Memory` store (`scratch`); production `most-sends := 2`. Why clean: a restart that empties `seq-of` only stops
the sender resending that transfer (the timer handler finds `none` and does nothing); sends stay durable and
bounded, completion still needs an acknowledgement, which follows a credit, and the receiver still deduplicates by
the number each instruction carries.

### handover (p2): base `bases/handover.allium`

A coordinator grants terms (`term := term + 1`) to nodes over a link; nodes write with the term they hold, at most
once per key per term (as repaired, below), and are never told they are deposed; the register applies a write when `t + tolerance >= highest` and sets `highest := t`.
Production `tolerance := 0`. Claims: `one-holder-per-term`, `terms-never-go-back`. Scopes: `fast` 2 nodes, 1 key,
numbers 2, 12 steps; `thorough` 3 nodes, 2 keys, 20 steps. Terms above 2 exceed the scope's numbers, so the explorer
cuts runs with a third grant; no planted run needs one.

**task-17 (p2a), configuration, shallow.** Change: production `tolerance := 1`. Bug: a write one term behind the
highest is applied. Run (nodes A, B; key k): 1. `hand-over A` (term 1). 2. nodes take `granted(A, 1)`.
3. `hand-over B` (term 2). 4. nodes take `granted(B, 2)`. 5. `write(B, k, 2, v)`. 6. register applies it (highest 2).
7. `write(A, k, 1, v)`. 8. register: 1 + 1 >= 2, applies it: applied terms 2 then 1, `terms-never-go-back` fails.

**task-11 (p2b), race, deep.** Change: the register keeps `highest(k)` per key. Bug: a deposed leader's write to a
key the new leader has not yet written is applied. Run (A, B; keys k1, k2): steps 1 to 4 as task-17; 5. B writes
k1 with term 2; 6. applied, `highest(k1)` 2; 7. A writes k2 with term 1; 8. `highest(k2)` is 0, so it is applied:
terms 2 then 1, `terms-never-go-back` fails. With one key the per-key fence is the global one.

**task-23 (p2c), crash interleaving, shallow.** Change: the register keeps `highest` in a `Memory` store (`cache`)
and the values in its transactional store. Bug: a process restart forgets the fence. Run: steps 1 to 6 as task-17
(highest 2); 7. `cache.process-restarts` (highest reads 0); 8. A writes k with term 1; 9. applied (1 >= 0): terms 2
then 1, `terms-never-go-back` fails.

**task-08 (p2d), clean.** Changes: the coordinator keeps `holder` in a `Memory` store.
Why clean: forgetting `holder` only lets the coordinator re-grant to the node that already holds the lease, with a
new term, since `term` is in the transactional store; terms stay unique and the register's fence is unchanged.

### broadcast (p3): base `bases/broadcast.allium`

A publisher sends each notice to subscribers A and B over their own links, records each subscriber's
acknowledgement in its own flag, resends (on an any-time timeout, up to 3 sends) only to subscribers that have not
acknowledged, and marks the notice complete when both flags are set. Each subscriber handles a notice once (`done`)
and acknowledges every copy. Queues hold 4. Claims: `complete-only-if-handled-by-both`, `a-handles-once`,
`b-handles-once`. Scopes: `fast` 1 notice, 12 steps; `thorough` 2 notices, 24 steps.

**task-01 (p3a), duplication by retry, shallow.** Change: one counter `acks(m)` replaces the two flags; either
subscriber's acknowledgement adds one, and the notice completes at 2; resends go to both. Bug: duplicate
acknowledgements from one subscriber (it acks every copy) count twice. Run (notice m): 1. `publish m`. 2. timer
fires: resend to A and B. 3. A takes the first copy: handles, acks. 4. A takes the second: duplicate, acks.
5. publisher takes A's first ack (1). 6. takes A's second (2): complete, but B has handled nothing:
`complete-only-if-handled-by-both` fails.

**task-10 (p3b), race, deep.** Change: subscriber B remembers only the last notice it handled (`last`), not every
notice. Bug: a resent notice that arrives after a later one is handled again. Run (m1, m2): 1. `publish m1`.
2. `publish m2`. 3. B takes m1 (handles, last m1). 4. B takes m2 (handles, last m2). 5. timer for m1 fires: B's
acknowledgement of m1 has not been taken by the publisher, so m1 is resent to A and B. 6. B takes m1: last is m2, so
it handles m1 again: `b-handles-once` fails. With one notice, last-only is the same as per-notice.

**task-13 (p3c), race, shallow.** Change: subscriber A acknowledges on receipt and handles later in a separate
action `work`. Bug: the publisher can complete a notice A has acknowledged but not yet handled. Run: 1. `publish m`.
2. A takes it: pending, acks. 3. B takes it: handles, acks. 4. publisher takes A's ack. 5. publisher takes B's ack:
complete, while A has not handled m: `complete-only-if-handled-by-both` fails. (A's `work` would handle it later;
the claim is about the moment of completion.)

**task-09 (p3d), clean.** Changes: resends go to both subscribers whatever has been acknowledged; production
`most-sends := 2`; the two outgoing queues hold 3. Why clean: extra copies reach a subscriber that has already
handled the notice and are only acknowledged; completion still needs both flags, each set only by that subscriber's
acknowledgement, which follows its handling. A resend into a full queue only waits.

### schedule (a1): base `bases/schedule.allium`

Fixed-payment schedule: `issue` sends a regular instalment of `payment(l)` while `outstanding(l) > payment(l)`;
`issue-last` sends what remains once `outstanding(l) <= payment(l)` and closes with the count. Claims:
`never-beyond-principal`, `closes-at-principal`, `no-instalment-above-payment`, `no-empty-instalment`,
`count-matches`. Scopes: `fast` 1 loan, numbers 2, 8 steps; `thorough` 2 loans, numbers 3, 12 steps.

**task-16 (a1a), boundary, shallow.** Change: `issue`'s guard keeps only `outstanding(l) >= payment(l)` (the strict
test is gone). Bug: when what remains equals the payment, a regular instalment is issued and the last instalment is
then empty. Run (principal 1, payment 1): 1. `issue`: instalment 1, outstanding 0. 2. `issue-last`: instalment 0:
`no-empty-instalment` fails.

**task-14 (a1b), shared state, deep.** Change: `issued` is one counter for the whole book, not per loan. Bug:
instalment numbers and the closing count run across loans. Run (two loans, principal 1, payment 1 each):
1. `issue-last` L1 (count 1). 2. `issue-last` L2: `issued` is 2, so L2 closes with count 2 after one instalment:
`count-matches` fails. With one loan it is the per-loan counter.

**task-07 (a1c), off by one, shallow.** Change: `issue-last` sends the closing before it increments `issued`.
Bug: effects in a step happen in order, so the closing's count is one short. Run (principal 1, payment 1):
1. `issue-last`: closing count 0, one instalment: `count-matches` fails.

**task-24 (a1d), clean.** Changes: instalments are numbered `issued(l) + 1` before the increment; the guards are
written `outstanding(l) >= payment(l) and outstanding(l) != payment(l)` and `payment(l) >= outstanding(l)`; `fast`
is 6 steps. Same behaviour as the base.

### fees (a2): base `bases/fees.allium`

**Withdrawn 2026-12-22 (G6), restored the same day (G6a).** Restored once allium-tools 46ca1ab stopped cutting
runs on a value in a queue no component receives from: task-03 then reads no violation at both scopes (exit 0) and
task-04's planted bug fails `fees-within-cap` at `thorough` in 4 steps. As first withdrawn: The fees base and its four tasks (task-03, task-04, task-06, task-21) left the
gauntlet: in the pilot every tool run on it was cut at step 1 (each debit carries cost plus fee, above the scope's
numbers), so the tool can reach none of its bugs. The files are kept; the tasks are disabled in the config. A
replacement arithmetic base comes once the tool can reach such specs.

`quote` prices a payment (domestic fee if the payment's currency is the account's, foreign fee otherwise, either
cut to what is left under the account's cap) and reserves it in `used`; `settle` posts the debit (cost plus fee)
and the fee. Claims: `one-fee-per-payment`, `fees-within-cap`, `domestic-pays-at-most-domestic-fee`,
`foreign-pays-at-most-foreign-fee`, `debit-is-cost-and-fee`. Scopes: `fast` 1 account, 2 currencies, 1 payment,
numbers 2, 8 steps; `thorough` 2 payments, numbers 3, 12 steps. `home` (the bank's own currency) is declared and
unused in the base.

**task-21 (a2a), currency, shallow.** Change: the foreign test compares the payment's currency with `home`, not
with the account's currency. Run (currencies c1 = home, c2; account in c2 with domestic fee 0, foreign fee 1, cap 1;
payment in c2): 1. `quote`: c2 != home, so the foreign fee 1. 2. `settle`: a fee of 1 on a payment in the account's
own currency, above the domestic fee 0: `domestic-pays-at-most-domestic-fee` fails.

**task-04 (a2b), check and update split, deep.** Change: `used` is increased at `settle`, not at `quote`. Bug: two
payments quoted before either settles are both priced against the whole cap. Run (cap 1, domestic fee 1, two
domestic payments from the one account): 1. quote p1 (fee 1). 2. quote p2 (used still 0: fee 1). 3. settle p1.
4. settle p2: fees 2 > cap 1, `fees-within-cap` fails.

**task-06 (a2c), stale term, deep.** Change: where the fee is cut to the cap, it is set to `cap(from(p))`, not
`cap(from(p)) - used(from(p))` (both branches). Bug: the second payment past the cap is charged the whole cap again.
Run (cap 1, domestic fee 1, two domestic payments): 1. quote p1: fee 1, used 1. 2. quote p2: 0 >= 1 is false, fee
`cap` = 1, used 2. 3, 4. settle both: fees 2 > 1, `fees-within-cap` fails. With one payment `used` is 0 and the two
expressions agree.

**task-03 (a2d), clean.** Changes: one action `charge` prices, reserves and posts in one step (no `quoted` stage);
comparisons written the other way round; scopes 6 and 10 steps. Same pricing as the base.

### allocation (a3): base `bases/allocation.allium`

One action applies a repayment to fees, then interest, then principal, each part the lesser of what is left and
what is due, the rest held as credit, and lowers the dues. Claims: `applied-once`, `whole-amount-allocated`,
`no-bucket-overpaid`, `in-order`, `credit-only-when-clear`. Scopes: `fast` 1 loan, 1 repayment, numbers 2, 6 steps;
`thorough` 2 repayments, numbers 3, 10 steps. The `fast` run took about 5 minutes on the base and up to about 25 minutes on a variant in
the reads check (wall time only; no verdict was looked at).

**task-18 (a3a), allocation order, shallow.** Change: interest is taken before fees. Run (fees 1, interest 1,
principal 0, repayment 1): 1. `apply`: interest 1, fees 0: `in-order` fails (interest paid while fees are owed).

**task-12 (a3b), missing update, deep.** Change: the dues update lowers interest and principal but not fees. Bug: a
second repayment pays the same fees again. Run (fees 1, nothing else owed; two repayments of 1 on the loan):
1. apply r1: fees 1. 2. apply r2: fees still due 1, paid again: fees paid 2 > owed 1, `no-bucket-overpaid` fails.

**task-20 (a3c), state carried across, deep.** Change: `left` is kept per loan, starts at 0 and each repayment adds
its amount to it. Bug: an earlier repayment's credit is counted again in the next repayment's allocation. Run
(nothing owed; two repayments of 1): 1. apply r1: credit 1. 2. apply r2: left 1 + 1 = 2, credit 2, but r2's amount
is 1: `whole-amount-allocated` fails. With one repayment left starts at the amount, as in the base.

**task-19 (a3d), clean.** Changes: the allocation is sent and the repayment marked applied before the dues are
lowered; scopes 4 and 8 steps. The event's fields are the per-repayment parts, which the dues update does not touch,
so the same events result.

## Repairs after the pilot's tool-alone check (2026-12-22, G5)

- **Remittance base: instruction and acknowledgement queues hold 8, not 4** (base and task-02, task-05, task-15,
  task-22). The tool-alone pilot found the base itself failing the checker's own `deadlock-free` check at
  `thorough` (exit 3, 8 steps): with two transfers, three sends each and the receiver's machine down, the six
  instructions do not fit four slots, and the sender's next resend waits for room that never comes. No stated claim
  breaks, but a base that fails on its own confounds its tasks. Eight slots hold every send two transfers can make
  (2 × 3). The planted bugs and their runs are unchanged.
- **task-02 (p1d) re-planted.** As first written it kept the attempt counter `sends` in `Memory`; a process restart
  reset it, so the sender could resend without bound and fill the queue while the receiver was down (`deadlock-free`
  fails at `fast`, 9 steps, and at `thorough`). Now the attempts stay in the journal and the harmless `seq-of` is the
  `Memory`-held state, so the clean variant still has a `Memory` store, as task-22 does.
- **Handover base: a node writes at most once per key per term, and the writes queue holds 12** (base and task-08,
  task-11, task-17, task-23). The tool-alone pilot found task-08 failing `deadlock-free` at `fast` and `thorough`
  (8 steps): with the register's machine down, a node's unbounded writes fill the queue and the next write waits for
  ever. The base has the same shape, so it is repaired, not the variant. Lowering the register's crash dial would
  also have passed, but B4 forbids lowering a dial to make a run pass; the design is bounded instead. Twelve slots
  hold every write the scopes allow (3 nodes × 2 keys × 2 terms). The planted runs need one write per node and key
  and are unchanged. task-08 loses its earlier second change (a writes queue of 3).

## Counts after G6 and G6a (2026-12-22)

G6 withdrew the fees base (five bases, 20 tasks); G6a restored it the same day. The counts are again those of the
summary: six bases, 24 tasks, 18 bugged (9 shallow, 9 deep), 6 clean.
