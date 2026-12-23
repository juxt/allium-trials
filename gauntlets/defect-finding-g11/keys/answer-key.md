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
