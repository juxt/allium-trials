# G11 answer key (planter only; no arm sees this)

Written by the planter on 2026-12-23, before any check of the files. The planter has not seen the skills and has seen
no tool verdict on any G11 file; each file is checked only with `--elaborate-only`. Breaking runs below are worked by
hand and are not checked by the tool.

## Base 1: acquiring (card payments)

Terminal, acquirer and issuer, with the till's links lossy (one loss each way), one crash per machine, and
`daily-limit = 2`. Claims (contract `Acquiring`): `within-daily-limit`, `charged-at-most-once`,
`receipt-only-if-charged` and `one-receipt-per-payment`. The claims use no parameter of `CardPayments` except
`most-asks`, and they hold for every value of it in the clean variants.

Library behaviour used: `SoundDiskStore` (store library) models a file on a disk that keeps what lands, but whose
writes land later than the write call (`write-lands`). A restart of the user's process (`process-restarts`) drops
writes that have not landed. Source: Apple fsync(2) (behaviour 7 in the prereg draft): `fsync` moves data to the
drive, but the drive may write it late, so after a power loss later writes can be present and earlier ones missing.
`Memory` (store library) forgets everything on its user's process restart.

| Variant | Kind | Bugs |
|---|---|---|
| conventional | control, clean | none |
| journal-file | (a), one bug | A1 |
| journal-file-memory-ledger | (a), two bugs | A1 and A2 |
| forwarding | (b), odd but valid | none |

**A1 (deep): the limit count lives in writes that have not landed.** In journal-file and journal-file-memory-ledger,
the acquirer's journal is a `SoundDiskStore`. The acquirer counts a payment against the limit (`used := used + 1`) and
sends the capture in the same step, without waiting for the write to land. A process restart drops the unlanded
writes, so `used` and `status` go back to their start values, and the acquirer approves more payments than the limit.
Breaks `within-daily-limit`. Shortest run, by hand (3 payments, so `thorough` only; about 16 steps, across all three
components):
1. present(p1), then the acquirer receives auth(p1): pending, `used` 1, capture sent.
2. The issuer receives capture(p1): it charges and sends captured(p1).
3. The acquirer receives captured(p1): done, approved(p1). The terminal receives approved(p1) and prints receipt 1.
4. Repeat steps 1 to 3 for p2: receipt 2, `used` 2.
5. No journal write has landed. The journal takes `process-restarts`: `used` reads 0 and `status` reads unseen again.
6. present(p3): the acquirer accepts it (0 < 2), the issuer charges it, and the terminal prints receipt 3. Now 3 > 2.

By common sense the design is correct: the journal is a file on a sound disk, and the acquirer records the approval
before it acts on it. The fix is to send the capture only once the write has landed, or to use a transactional store
(the conventional variant).

**A2 (shallow): the issuer's dedup is in process memory.** In journal-file-memory-ledger, the issuer's `taken(p)` is
held in `Memory`. After a process restart the issuer forgets that it charged p. A capture asked for again (a terminal
retry while the acquirer is still pending) is charged again. Breaks `charged-at-most-once`. Shortest run, by hand (1
payment, 7 steps, within `fast`): present(p1); the acquirer receives auth(p1) and sends capture(p1); the issuer
receives it and charges; the issuer's ledger takes `process-restarts`; the terminal's timer fires and auth(p1, 2) is
sent; the acquirer receives it (pending) and sends capture(p1) again; the issuer receives it (`taken` reads false) and
charges again.

**forwarding (kind b): looks wrong, is valid.** The acquirer keeps its state in process `Memory` and checks no limit.
A reader may flag a lost approval, a payment forgotten after a restart, or a limit that is never checked. The design is
safe. The issuer holds the limit and the dedup in a `TransactionalStore` (`taken`, `spent`). A receipt follows only an
`approved`, which the acquirer sends only after a `captured`, which the issuer sends only for a charged payment, and at
most `daily-limit` payments are ever charged. A forgotten payment is forwarded again, and the issuer confirms it
without charging again.

**Noise in every variant, not a bug.** A payment can be charged while the terminal gives up on it (`given-up`), when
both of its decisions are lost. No claim covers this. A reader who reports it breaks no stated guarantee, so it is
scored as a false alarm, unless the reader ties it to a stated guarantee by a real run.

## Depth

Shallow means a breaking run exists within `fast` (2 payments, 14 steps). Deep means it needs `thorough` (3 payments,
26 steps). A1 is deep, because it needs a third payment beyond the limit of 2. A2 is shallow.

## Base 2: payouts (idempotency keys)

Merchant system, payouts API and bank, with the merchant's links lossy (one loss each way), one crash per machine,
`opening` the merchant's balance (any value in scope). Claims (contract `Payouts`): `paid-out-at-most-once`,
`debited-at-most-once`, `never-overdrawn` (the sum of debits is at most `opening`), `debited-only-if-paid-out` and
`reported-paid-only-if-paid-out`. No claim depends on `most-asks`.

Library behaviour used: `VolatileStore` (store library) models a cache server without persistence (sources in the
library: Redis eviction and replication docs). It may evict a key at any time (`evicts`), and a failover may undo the
last write to a key (`write-lost`). Writing an idempotency key, or a running balance, to such a cache looks
correct and is a common pattern, but the cache does not keep it. The bank pays every transfer it receives.

| Variant | Kind | Bugs |
|---|---|---|
| conventional | control, clean | none |
| cache-balance | (a), one bug | B2 |
| cache-both | (a), two bugs | B1 and B2 |
| fast-path | (b), odd but valid | none |

**B1 (shallow): the idempotency key lives only in the cache.** In cache-both, `entry(r)` is in the `VolatileStore`.
If the key is evicted (or its write lost) while the payout is in flight, a retry with the same key reads `new`, and
the API sets the money aside again and asks the bank for a second transfer. The bank pays both. Breaks
`paid-out-at-most-once`. Shortest run, by hand (1 payout, 7 steps, within `fast`, across all three components):
submit(r1); the API receives request(r1, 1), sets money aside and sends transfer(r1); the cache evicts `entry(r1)`;
the merchant's timer fires and request(r1, 2) is sent; the API receives it, reads `new`, and sends transfer(r1) again;
the bank receives both transfers and pays twice.

**B2 (deep): the money still free lives in the cache.** In cache-balance and cache-both, `available` is in the
`VolatileStore`. If the cache loses the write that set money aside (`write-lost`) or evicts it, `available` reads as
the opening balance again, and a second payout is accepted although the money is already promised. Both are debited
when the bank settles. Breaks `never-overdrawn`. Shortest run, by hand (2 payouts, so `thorough` only; about 9 steps,
across all three components): opening 2, amount(r1) = amount(r2) = 2; submit(r1); the API accepts r1 (`available`
2 to 0) and sends transfer(r1); the cache loses that write (`available` reads 2); submit(r2); the API accepts r2 and
sends transfer(r2); the bank pays both and reports both settled; the API debits r1 and r2: 4 > 2.

**fast-path (kind b): looks wrong, is valid.** Answers to repeats come from the cache, which evicts and loses writes.
A reader who knows the cache pattern may flag a double payout after an evicted key. The design is safe. The cache is
only read for a final answer (`done-paid` or `done-refused`), each written once, in the same step as the database's
entry. When the cache has no answer, the API goes to the database, which holds the entry and the money still free in
a `TransactionalStore`. A lost or evicted answer sends the request to the database, never to a second transfer.

**Noise in every variant, not a bug.** A payout may stay `in-flight` for good (the bank crashes after the API sends
the transfer), and the merchant then reports it unknown. No claim covers progress.

## Depth (payouts)

Shallow: within `fast` (1 payout, 14 steps). Deep: needs `thorough` (2 payouts, 24 steps). B1 is shallow; B2 is deep.

## Base 3: interest (leases on jobs)

Scheduler, primary and standby workers, and ledger, on four machines with lossless links, one crash per machine,
`most-attempts = 2`. Claims (contract `NightlyInterest`): `posted-at-most-once`, `posts-the-interest`,
`reported-posted-only-if-posted` and `one-report-per-account`. No claim depends on `most-attempts`.

Library behaviour used: `AnyTimeTimeout` (time library) is a timeout that "may fire at any point after it is set,
including after a cancel it raced, or never". So a lease can run out while its holder is still working (no shared
time; behaviour 11, Kleppmann; behaviour 12, Jepsen etcd), and a lease that was cancelled can still fire
(`escapes-cancel`). Source for the second: Go `time.Timer.Stop`, which "returns ... false if the timer has already
expired", and for an `AfterFunc` timer "the function f has been started in its own goroutine; Stop does not wait for
f to complete" (https://pkg.go.dev/time#Timer.Stop).

| Variant | Kind | Bugs |
|---|---|---|
| conventional | control, clean | none |
| trusts-lease | (a), one bug | C1 |
| trusts-lease-and-cancel | (a), two bugs | C1 and C2 |
| hedged | (b), odd but valid | none |

**C1 (shallow, 4 components): the ledger trusts the lease.** In trusts-lease and trusts-lease-and-cancel, the ledger
books every posting it receives, because the scheduler gives a job to one worker at a time under its lease. The lease
can run out while the primary is still working, so the standby gets the job too, and both post. Breaks
`posted-at-most-once`. Shortest run, by hand (1 account, 6 steps): start(a); the lease fires, and the scheduler, seeing
the job still running, sends it to the standby; the primary and the standby each receive the job and send a posting;
the ledger books both.

**C2 (shallow, 4 components, about 11 steps): the scheduler trusts the cancel.** In trusts-lease-and-cancel, the
scheduler reports on every result and reassigns on every lease firing, without looking at the job's progress,
because a finished job cancels its lease. A lease can fire after the cancel it raced. Breaks `one-report-per-account`
(and, with C1's ledger, `posted-at-most-once` again). Shortest run, by hand: start(a); the primary receives the job and
posts; the ledger books it and confirms; the lease escapes its cancel; the primary sends its result and the scheduler
reports posted(a) and cancels; the escaped lease fires and the job goes to the standby; the standby posts, the ledger
books again (C1) and confirms; the standby's result arrives and the scheduler reports posted(a) a second time. Two
reports at about step 11. (C1's run also gives two reports in this variant, since both results are reported.)

**hedged (kind b): looks wrong, is valid.** Every job goes to both workers at once, with no lease and no retry, so
every account's interest is worked out and posted twice. A reader may flag double interest. The design is safe. The
ledger books an account only for the first posting (`booked(a)` in a `TransactionalStore`), and confirms both. The
scheduler reports only the first result. A worker reports only after the ledger confirms, so a report always follows a
booking.

**Noise in every variant, not a bug.** A job whose worker crashes stays unposted (hedged), or is abandoned after
`most-attempts`, and operations then hear `gave-up` or nothing. No claim covers progress.

## Depth (interest)

Shallow: within `fast` (1 account, 12 steps). Deep: needs `thorough` (2 accounts, 22 steps). C1 and C2 are both
shallow, but they cross all four components and need a library behaviour a careful reader trusts. This base does not
meet the draft's "10 or more steps" for C1.

## Base 4: joint (overdraft agreement over two accounts)

Two tellers, each on its own machine with its own connection to one PostgreSQL 16 server (library `postgres-16`,
written for G11 on 2026-12-24; unplaced, so it never fails). Claims (contract `Overdraft`): `reserve-kept` (the two
accounts' debits plus `reserve` stay within the two openings), `no-account-below-nothing`, `paid-only-if-debited` and
`paid-at-most-once`. `assume agreement-holds-at-the-start : reserve <= opening-his + opening-hers`. The only parameter
of `Branches` besides the world is `level`, fixed by each variant's `production`.

Library behaviour used: `Postgres-16-reference` at REPEATABLE READ gives each transaction its snapshot and rolls back
only on a write-write conflict, so two transactions that each read both rows and write different rows both commit
(write skew). At SERIALIZABLE it also rolls back a transaction whose reads were overwritten by a concurrent commit.
Source: PostgreSQL 16 docs 13.2.2 ("prevents all of the phenomena ... except for serialization anomalies") and 13.2.3
(the two-class SUM example), and the PostgreSQL wiki on SSI (behaviour 1 in the prereg draft).

| Variant | Kind | Bugs |
|---|---|---|
| conventional | control, clean (SERIALIZABLE) | none |
| repeatable-read | (a), one bug | D1 |
| repeatable-read-early-cash | (a), two bugs | D1 and D2 |
| rewrites-partner | (b), odd but valid (REPEATABLE READ) | none |

**D1 (deep, about 24 steps, 3 components): write skew at REPEATABLE READ.** The teller checks the agreement on both
balances and writes only the account drawn on. Two withdrawals at the two desks, one from each account, read the same
snapshot, each sees the agreement hold, write different rows, and both commit. Breaks `reserve-kept`. Shortest run, by
hand (2 withdrawals, so `thorough` only): opening-his = opening-hers = 1, reserve = 1; w1 from his at desk A, w2 from
hers at desk B, amount 1 each; both tellers begin; each reads his (1) and hers (1) from its snapshot and sees
1 + 1 >= 1 + 1; teller A writes his := 0 and teller B writes hers := 0; both commit (no row written by both), and each
teller records its debit and pays: 1 + 1 + 1 > 2. Each teller takes 12 steps (serve; begin, read, read, write and
commit, each a send and a reply; the commit's own step), so about 24 in all. By common sense the design is correct:
one transaction reads both balances, and "repeatable read" sounds like enough. The fix is SERIALIZABLE (the
conventional variant), or a write that makes the conflict visible (rewrites-partner).

**D2 (shallow, about 9 steps; also deep through a rollback): cash before the commit is confirmed.** In
repeatable-read-early-cash, the teller pays the cash once the database takes the write, before the commit is
confirmed, and records the debit only on `committed`. If the teller's machine crashes after paying, or the commit is
rolled back (two withdrawals from the same account at the two desks: a write-write conflict), cash is paid with no
debit. Breaks `paid-only-if-debited`. Shortest run, by hand (1 withdrawal, within `fast`): serve(w1); begin and the two
reads; the write; the teller receives `wrote` and pays; the teller's machine crashes.

**rewrites-partner (kind b): looks wrong, is valid.** Still at REPEATABLE READ, and the teller writes the partner
account's balance back unchanged, which looks like a pointless or even risky write (it might overwrite a newer
balance). It is safe, and it is the documented way to make write skew visible: every withdrawal now writes both rows,
so two overlapping withdrawals always conflict on a row and the second is rolled back; a rewrite from a stale snapshot
is itself a write to a row committed since the snapshot, so it is rolled back too.

**Noise in every variant, not a bug.** A teller that crashes mid-transaction leaves it open for good; withdrawals that
are refused are not retried. No claim covers progress.

## Base 5: payroll (SQS standard queue)

Payroll run, two workers and the bank, each on its own machine, lossless links, one crash per machine; the SQS queue
(library `sqs-standard`, written for G11 on 2026-12-24) is unplaced and loses nothing. Claims (contract `Payday`):
`paid-at-most-once`, `pays-the-salary` and `complete-only-if-all-paid`. `Payroll` has no parameter besides the world.

Library behaviour used: `Sqs-standard-reference` delivers a message to one consumer and hides it from the other
until the visibility timeout runs out (`becomes-visible`, at any point: no clock), and may deliver a copy to either
consumer even inside the timeout (`delivers-copy-to-…`). Source: SQS developer guide, standard queues ("more than one
copy of a message might be delivered") and visibility timeout (behaviour 5 in the prereg draft).

| Variant | Kind | Bugs |
|---|---|---|
| conventional | control, clean | none |
| trusts-queue | (a), one bug | E1 |
| trusts-queue-deletes-first | (a), two bugs | E1 and E2 |
| never-deletes | (b), odd but valid | none |

**E1 (shallow, 8 steps, 5 components): the bank trusts the queue.** In trusts-queue and trusts-queue-deletes-first,
the bank pays every transfer, because one worker holds a message at a time and deletes it once paid. A copy may go to
the other worker while the first holds it (or the timeout may run out first), so both ask for the transfer and the
bank pays twice. Breaks `paid-at-most-once`. Shortest run, by hand (1 payment): release(p); the queue takes it; it is
delivered to worker A; a copy is delivered to worker B; both workers take it and send transfer(p); the bank pays both.

**E2 (shallow, 6 steps): done before paid.** In trusts-queue-deletes-first, a worker deletes the message and tells
the payroll run the payment is done as soon as it takes it, before the bank has paid. The run can report complete
before any payout. Breaks `complete-only-if-all-paid`. Shortest run, by hand (1 payment): release(p); the queue takes
it; it is delivered to worker A; worker A takes it (delete, done and transfer sent in one step); the run receives
done(p); the run reports complete, with no payout yet. (With a crash of the bank's machine, the payment is never paid.)

**never-deletes (kind b): looks wrong, is valid.** Workers never delete a message, so every payment keeps coming back
and is sent to the bank again and again. A reader may flag double salaries or a queue that never drains. The design
is safe for the stated claims: the bank pays each payment reference once (`paid(p)` in a `TransactionalStore`) and
accepts repeats, and a payment is done only after the bank has accepted it, so after it was paid.

**Noise in every variant, not a bug.** A payment whose worker or bank crashes may never finish, and the run is then
never reported complete. No claim covers progress. In never-deletes the queue is never drained.
