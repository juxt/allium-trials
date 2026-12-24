# Defect-finding gauntlet G11: pre-registration (DRAFT, 2026-12-23)

Status: a draft for the authority. It is not ratified and nothing has run. When the authority accepts it, it becomes
`prereg.md`, and any later change goes below a dated line. Decisions behind it: allium-rnd `DECISIONS.md` G10 and
G11 (715e668), G9. The basis is run-001's analysis (allium-rnd
`frontier/increments/gauntlet-run-001-analysis-2026-12-23.md`, 15fabf4) and `harder-gauntlet-2026-12-23.md`.

## A conflict to settle first

G11 says that the next gauntlet "uses a less capable reader, Sonnet, for every arm, to rule out frontier-model
expertise". Run-001 already used Sonnet. Its config, its metadata.json and every transcript give
`claude-sonnet-5-5` for readers and the adjudicator. Sonnet for every arm does not change the reader. This draft uses
Sonnet as G11 says. Proposal P2 below adds a less capable reader (`claude-haiku-5-5`) for the authority to accept or
cut.

## Claim

Stated before any task is planted.

**C1 (G11).** A reader who has the spec, the library specs of the systems it uses and the Allium tool can do two
things that an equally careful reader with only the spec cannot do as reliably:

- **(a) Find a design that looks correct but fails.** By common sense the design is correct. It fails because of
  how a system it depends on really behaves. That behaviour is surprising, poorly known or undocumented, and the
  library spec makes it explicit. Example: a check-then-insert under PostgreSQL REPEATABLE READ that relies on the
  check, which write skew defeats.
- **(b) Accept an odd design that is valid.** The design looks wrong or unusual, so a reader may flag it. It is safe
  because of a behaviour that the library spec states. Example: no lock at all, because every write carries a fencing
  token that the store checks.

**C2.** On kind (b), arms with the tool raise fewer false alarms than spec-only.

**Null.** C1(a) is null if spec-only finds each kind-(a) bug within one run of the best tool arm's count, on every
task. C1(b) and C2 are null if spec-only raises a false alarm on the kind-(b) tasks in no more runs than the tool arms,
plus one.

**Pass.** C1(a) passes if, on at least two kind-(a) bugs, a tool arm finds the bug in at least four of five runs and
spec-only finds it in at most two of five. C1(b) passes if, on at least two kind-(b) tasks, spec-only raises a false
alarm in at least three of five runs and a tool arm in at most one.

Anything between is reported as it falls, per task, with no verdict on C1.

## Tasks

- **Realistic size.** Each base is 300 to 600 lines, with three or more components and the library specs they import.
  The size is like race 04 and specimen 14, not run-001's 84 to 210 lines.
- **Long breaking runs.** Each kind-(a) bug has a shortest breaking run of 10 steps or more, or one that crosses three
  or more components, or both. The bug needs one of the library behaviours below. A reader who does not know the
  behaviour cannot find the bug from the design alone.
- **Zero to two bugs a task.** The prompt does not say how many. A task can have no bug, so the reader must decide when
  to stop.
- **Variants per base** (four):
  - one kind-(a) bug;
  - two kind-(a) bugs, or one kind-(a) bug and one kind-(b) odd part;
  - kind (b), an odd but valid design with no bug;
  - a conventional clean design, as a control.
  The key records the kind and the depth of each variant. The planter writes the key before any check.
- **Blind planting.** The planter never sees the skills, and never sees a tool verdict on any G11 task. Each file is
  checked only with `--elaborate-only` (parse, type check and elaborate with its libraries). A base that turns out to
  fail on its own shows as a failure on its clean variant. As in run-001, it is then repaired under a dated line before
  any reader runs it.
- **The libraries say where each behaviour comes from.** Each library component that carries a surprising behaviour
  cites its source (below) in a comment. The library is shared by every variant, so its comments do not point at the
  bug.

## Arms

All readers use `claude-sonnet-5-5`, with 5 runs per task per arm and the fixed prompt from run-001.

- **spec-only (R1).** The spec and its library specs. No tool.
- **spec-cli (R2).** As R1, with the checker on PATH.
- **spec-skills.** As R2, with the v4 skills loaded.
- **tool-alone (T).** The checker on every declared scope, by script.

Proposals for the authority to accept or cut:

- **P1: a prose arm.** The same design written in prose, with each dependency named and its version or setting given
  (for example "PostgreSQL 16 at REPEATABLE READ" or "Kafka 3.7 consumer group, offsets committed after processing").
  There is no library spec and no tool. This arm tests whether the explicit library spec matters, or whether a reader
  who knows the named system does as well. Cost: one prose version per variant, written by the planter from the key
  before any run, and one more reader arm.
- **P2: a less capable reader.** Run spec-only and spec-cli again with `claude-haiku-5-5`. This tests G11's real
  question, the reader's capability, which Sonnet for every arm cannot test.

## Isolation and limits

- **G9, as built (runner 7eaecaa).** Each reader cell gets its own sandbox profile. The profile denies `/private/tmp`,
  the other sessions' project folders in the CLI config, the config backups, `~/.claude-code-router` and the released
  v3 `allium`. TMPDIR and CLAUDE_CODE_TMPDIR are in the cell's own workspace. The outside-path scan counts the reader's
  own project folder as inside.
- **A memory cap on the readers' checker runs (new).** In run-001, one reader's checker run used about 32 GB. The
  checker's `--memory-budget` limits each exploration, not the process. A reader can raise it, and many explorations
  can run at once. The proposal: the runner installs the checker behind a wrapper. The wrapper runs it with at most 4
  jobs and kills the process tree when its resident memory goes above 8 GiB. It then tells the reader in plain words
  that the run was stopped at the cap. The tool-alone arm gets the same cap. The cap is tested under `sandbox-exec` and
  recorded before the first cell.
- The isolation probe runs before the first reader cell, as in run-001.

## Measures and adjudication

As run-001, with these changes:

- **Kind (a).** Found or missed per bug. On a two-bug task, each bug is scored on its own. An inconclusive tool run
  on a task with a known bug is a miss.
- **Kind (b).** A reported bug in the odd part is a false alarm, unless the adjudicator replays it as real. The tool
  arms' verdicts on the claims that the odd part serves are recorded: proved, or no violation within the scope.
- **Other real.** A real bug that the key does not list is replayed. If it lies in the base, the base leaves scoring
  for every arm, as in run-001. Run-001 found one such bug, in a parametric claim, so the planter states for each base
  which parameter values its claims cover. Each base declares in `production` the values that the claims must hold
  for.

## Surprising real-system behaviours

These are sources for kind-(a) bugs and kind-(b) designs. Each was checked against its source on 2026-12-23. "Library"
names the gauntlet library that models the behaviour today, or says what is still missing.

| # | Behaviour | Source | Library |
|---|---|---|---|
| 1 | PostgreSQL REPEATABLE READ allows serialization anomalies (write skew). The docs say business rules "are not likely to work correctly without careful use of explicit locks". SERIALIZABLE rolls one transaction back instead. | [PostgreSQL: Transaction Isolation §13.2.2-3](https://www.postgresql.org/docs/current/transaction-iso.html), [PostgreSQL wiki: SSI](https://wiki.postgresql.org/wiki/SSI) | `postgres-16` (written for G11, 2026-12-24): `Postgres-16-reference` at `repeatable-read` or `serializable`, two connections; simplifications stated in its source |
| 2 | MySQL InnoDB REPEATABLE READ: the snapshot applies to SELECT only. An UPDATE or DELETE acts on the newest committed rows, which the same transaction's SELECT cannot see. | [MySQL 8.0: Consistent Nonlocking Reads](https://dev.mysql.com/doc/refman/8.0/en/innodb-consistent-read.html) | missing |
| 3 | Kafka consumer groups are at-least-once. After a crash or rebalance, the new owner resumes from the last committed offset and repeats work done after it. A consumer that does not poll within `max.poll.interval.ms` leaves the group, and its later commit fails. | [KafkaConsumer javadoc (3.7)](https://kafka.apache.org/37/javadoc/org/apache/kafka/clients/consumer/KafkaConsumer.html) | `log`: `OrderedLog.resumes(c, p, o)` |
| 4 | Kafka consumers read uncommitted transactional records by default (`isolation.level=read_uncommitted`). | [Kafka consumer configs: isolation.level](https://kafka.apache.org/documentation/#consumerconfigs_isolation.level) | missing |
| 5 | SQS: a message that is not deleted before the visibility timeout (default 30 s) becomes visible again and goes to another consumer. Standard queues may deliver a message more than once even inside the timeout. | [SQS visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html) | `sqs-standard` (written for G11, 2026-12-24): `Sqs-standard-reference`, two consumers; visibility timeout, copies, any order |
| 6 | Google Cloud Pub/Sub redelivers a message that is not acknowledged before its ack deadline. Delivery is at-least-once. | [Pub/Sub lease management](https://docs.cloud.google.com/pubsub/docs/lease-management) | as 5 |
| 7 | macOS `fsync` moves data to the drive, but the drive may write it late and out of order. After a power loss, later writes can be present and earlier ones missing. Only `F_FULLFSYNC` asks the drive to flush. | [Apple fsync(2)](https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man2/fsync.2.html) | `store`: `DurableStore.write-lands`, `tears`, `disk-loses` |
| 8 | Linux before 4.13 could lose an `fsync` error and mark failed pages clean, so a retried `fsync` reported success while the data was gone. PostgreSQL now stops (PANIC) on an fsync failure. | [PostgreSQL wiki: Fsync Errors](https://wiki.postgresql.org/wiki/Fsync_Errors) | `store`: `DurableStore.write-fails` (retry semantics missing) |
| 9 | DynamoDB global secondary indexes update asynchronously and are eventually consistent. A query on a GSI can return results that are not up to date, and GSIs do not support strongly consistent reads. | [DynamoDB: Global Secondary Indexes](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/GSI.html) | missing (a lagging read view) |
| 10 | Stripe (API v1) removes an idempotency key after at least 24 hours. A retry after that is a new request. Reusing a key with different parameters is an error. | [Stripe: Idempotent requests](https://docs.stripe.com/api/idempotent_requests) | missing (a dedup window) |
| 11 | Lease-based locks do not give mutual exclusion when a holder pauses past its lease. The fix is a fencing token that the storage checks. | [Kleppmann: How to do distributed locking](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html) | race-gallery `lease` (draft); `time`: `AnyTimeTimeout.escapes-cancel` |
| 12 | etcd locks did not provide mutual exclusion in Jepsen's tests, even in healthy clusters, partly because of a bug where lease validity was not checked again after a lock wait. | [Jepsen: etcd 3.4.3](https://jepsen.io/analyses/etcd-3.4.3) | as 11 |
| 13 | MongoDB 4.2.6 transactions at snapshot read concern and majority write concern showed read skew, cyclic information flow and duplicated writes. | [Jepsen: MongoDB 4.2.6](https://jepsen.io/analyses/mongodb-4.2.6) | missing |
| 14 | GitHub, 21 October 2018: a 43-second network partition made the failover tool promote a replica in another region. Both sites then held writes that the other lacked, and the service was degraded for 24 hours. | [GitHub: October 21 post-incident analysis](https://github.blog/2018-10-30-oct21-post-incident-analysis/) | `network` partitions; failover missing |
| 15 | Wall clocks step back and jump (NTP corrections, leap smear). | [Google: leap smear](https://developers.google.com/time/smear) | `time`: `WallClock.steps-back`, `jumps` |

Kind-(b) designs that these behaviours make valid:
- writes that each carry a fencing token, which the store checks (11);
- consumer dedup by (partition, offset) stored in the same transaction as the effect (3);
- SERIALIZABLE with retry on serialization failure, and no explicit locks (1);
- a read from a lagging view only as a hint, with a conditional write on the base table (9).

## First bases

Planted on 2026-12-23 and 24 (allium-trials 4a33519, 33c727f, 7dc7e6e and the joint base after them): acquiring
(behaviour 7), payouts (a cache that evicts and loses writes, the library's Redis sources), interest (behaviours 11
and 12, with Go's `time.Timer.Stop` as source) and joint (behaviour 1, on the new `postgres-16` library). Its write
skew is the first deep bug that meets "10 steps or more": about 24 steps across three components. The tasks are 214
to 264 lines, below the 300 to 600 this draft asks for. A fifth base, payroll, rests on behaviour 5 through the new `sqs-standard` library. Behaviours 2, 9 and 10 still
need library components.

## What this draft does not decide

- The checker commit for the run. It must parse today's syntax (HF3), so it is later than run-001's a286d4a.
- The cap values (8 GiB and 4 jobs). These are a first proposal.
- Whether P1 and P2 run.
