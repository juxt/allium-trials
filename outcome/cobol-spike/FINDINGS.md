# Reverse-engineering real COBOL: what an afternoon on Bank of Z surfaced

Target: IBM's **Bank of Z** (`github.com/IBM/Bank-of-Z`), a real hybrid z/OS banking app, not a toy.
CICS and IMS transaction routing, 43 COBOL programs plus PL/I and assembler, DB2 and VSAM. The
brief was Manish's: take COBOL you did not write, reverse-engineer what it actually does, and surface
what a new owner could not get from the team's word. We focused on the money-movement core,
`XFRFUN.cbl` (funds transfer, ~2,000 lines).

Every finding below is the kind of thing that (a) is invisible unless you read the code closely,
(b) matters for modernisation, and (c) speaks to intermittent transaction deadlocks. Line references
are to `src/base/cics/cobol/XFRFUN.cbl` unless noted.

## 1. The concurrency-safety strategy is real, deliberate, and undocumented outside the code

To move money between two accounts XFRFUN must update two DB2 rows, which under concurrency is the
classic two-lock deadlock setup. The code defends against it by a global lock order: it always updates
the **lower-numbered account first**, regardless of transfer direction (line ~377):

```cobol
IF COMM-FACCNO < COMM-TACCNO      update FROM first, then TO
ELSE                             update TO first, then FROM
```

This is textbook deadlock avoidance (order locks by a global key). It is correct, and it is the single
most important fact about running this program safely, yet it lives nowhere but in this `IF`. A new
owner reverse-engineering the code learns the actual strategy; asking the team would, at best, get
folklore.

## 2. That safety silently depends on a single hard-coded sort code

The ordering in (1) uses the account number alone, not the full account key. It is only sufficient
because the whole bank runs on one sort code, hard-coded in a copybook (`SORTCODE.cpy`):

```cobol
77 SORTCODE  PIC 9(6) VALUE 987654.
```

So "order by account number" is safe today only because account number is globally unique today. The
day the estate becomes multi-sort-code (a merger, a second brand, a modernised multi-entity design),
ordering by account number alone stops preventing deadlock, and the deadlocks return. This is exactly
the kind of hidden assumption that a lift-and-shift or a reengineering can silently break, and that
nobody remembers to write down.

## 3. The deadlock-retry protection is asymmetric between the two accounts

This is the finding that speaks to "weird transactions deadlock intermittently."

The **TO-account** update paragraph (`UADT010`, lines 1042-1559) detects a DB2 deadlock and retries,
up to six times, rolling back and re-driving the whole transfer (lines 1199-1203, with
`GO TO UPDATE-ACCOUNT-DB2` at 1282 and 1479):

```cobol
IF SQLERRD(3) = 13172872
   DISPLAY 'DEADLOCK DETECTED!'
   ADD 1 TO DB2-DEADLOCK-RETRY
   IF DB2-DEADLOCK-RETRY < 6   ... rollback ... GO TO UPDATE-ACCOUNT-DB2
```

The **FROM-account** update paragraph (`UADF010`, lines 920-1037) has no such retry. It treats any
non-zero SQLCODE, a deadlock included, as a generic failure and exits (lines ~1014):

```cobol
IF SQLCODE NOT = 0
   MOVE 'N' TO COMM-SUCCESS
   MOVE '3' TO COMM-FAIL-CODE
   GO TO UADF999
```

Combine this with the lock order in (1). The contended (second) lock is the higher-numbered account.
So when the source account number is higher than the destination, the second, deadlock-prone lock is
taken in the FROM paragraph, which does not retry, and the transfer fails outright; when the source
number is lower, the contended lock is in the TO paragraph, which retries and recovers. The upshot is
that a transfer's resilience to a transient deadlock depends on the relative account numbers of the
two parties. That is a very plausible mechanism for "some weird transactions keep deadlocking" while
others silently recover.

Confidence: the code asymmetry is a fact (FROM has no deadlock retry, TO does). The runtime
consequence is a strong static hypothesis, worth confirming under load, but it is precisely the
hypothesis a new owner needs and cannot get by reading one paragraph or asking the team.

## 4. Two different deadlock mechanisms coexist in one program

Besides the inline `SQLERRD(3)` check in (3), there is a separate ABEND handler for the DB2 abend code
`AD2Z` (section `ABEND-HANDLING`, ~line 1930) that logs "DB2 DEADLOCK DETECTED IN XFRFUN" and, per its
own comment, records the abend and lets it proceed, no retry. So the program has two distinct notions
of "a deadlock happened," on two code paths, with different outcomes (retry versus abend). A
maintainer has to understand both and when each fires. This is the sort of divergence that makes
brownfield code hard to reason about and easy to get wrong when changing it.

## 5. Deadlock detection hangs on a magic number

The inline check is `IF SQLERRD(3) = 13172872`, a hard-coded DB2 reason code. If that code differs
across DB2 versions or configurations, the inline detection silently stops matching and the retry
never fires, degrading (3) further. A reverse-engineered spec flags this as a fragile external
dependency; reading past it is easy.

## 6. A documented business rule worth re-confirming: no overdraft check

The header states it plainly: *"No checking is made on overdraft limits."* A transfer can drive an
account negative with no limit test. It is documented intent, so not a bug, but it is exactly the kind
of load-bearing rule a new owner should surface and re-confirm before modernising, rather than
discover in production.

## What this demonstrates for a modernisation owner

Reverse-engineering one real COBOL program, in an afternoon, surfaced: the actual concurrency-safety
strategy, a hidden single-sort-code assumption that a rewrite could break, a deadlock-retry asymmetry
that plausibly explains intermittent transaction deadlocks, two divergent deadlock code paths, a
brittle magic-number dependency, and a load-bearing business rule. None of these are in any document.
All of them are what you must know to reengineer the system safely, to end the dependency on the few
people who "know" the code, and to hold a modernised replacement to the behaviour the original
actually has.

Honest scope: this is close reading distilled into behavioural findings, not a machine-checked proof.
The concurrency properties here (lock ordering, deadlock retry) sit outside what the current checker
verifies; their value is as captured, reviewable intent and as a targeted set of hypotheses to test.
The arithmetic core of the transfer (a successful transfer debits FROM and credits TO by the same
amount, and is atomic via rollback) is the part that distils into a checkable invariant.

Source: `IBM/Bank-of-Z` at `src/base/cics/cobol/XFRFUN.cbl`, `src/base/cics/copy/SORTCODE.cpy`.
