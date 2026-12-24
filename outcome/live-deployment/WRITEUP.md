# Monitoring a live deployment: a database setting breaks consistency under load, and the monitor catches it

2026-09-22. The strongest form of the monitoring case: not the code, not a reproduction of the code,
but a real database under real concurrent load, where the fault lives entirely in a deployment setting
far from the application logic, and monitoring the running system is what catches it.

## What we were testing

Generation and tests check the code. A monitor checks the deployed system. The sharpest version of
that distinction is a fault that is not in the code at all: the code is correct and unchanged, but a
setting in the environment breaks it under load. If monitoring earns its keep anywhere that nothing
else can reach, it is here.

## The setup

A real PostgreSQL database. A real concurrent workload: 20 worker threads, each making repayments on
the same account, doing the read-check-write pattern Fineract uses (read the balance, check it stays
at or above the floor, write the new balance and append a ledger row). The account starts at £1,000
with a £0 floor; every repayment is £10, so at most 100 of the 200 attempts should succeed.

Three deployment configurations. The application code and SQL are **identical** across the first two;
the only difference is one line setting the database transaction isolation level, a deployment knob
with no presence in the application logic:

- **READ COMMITTED** (Postgres default), plain read then write.
- **SERIALIZABLE** (isolation level only, identical code and queries, standard retry on conflict).
- READ COMMITTED **+ SELECT FOR UPDATE** (an explicit row lock), as a belt-and-braces third arm.

We then monitor the resulting live ledger with `allium monitor` against two consistency invariants:
the balance equals the initial amount minus the cumulative applied debits (the fundamental ledger
identity), and the balance never falls below the floor.

## What a null would have meant, and what we found

A null would have been: the misconfigured deployment stays consistent, or the monitor cannot tell the
correct and broken deployments apart. Neither happened.

| deployment config (app code identical across the first two) | repayments applied | lost updates | monitor verdict |
|---|---|---|---|
| READ COMMITTED, no lock | 200 (should be 100) | £1,900 every trial | **ledger_consistent VIOLATED** |
| SERIALIZABLE (isolation level only) | 100 | £0 | consistent |
| READ COMMITTED + row lock | 100 | £0 | consistent |

Three trials each, fully reproducible. Under the default isolation with no lock, the read-check-write
race lets workers read stale balances, all pass the floor check against those stale reads, and clobber
one another's writes: 200 repayments are recorded as applied while the balance only drops £100, so
£1,900 is conjured from nowhere and the £0 floor is defeated in reality. The live monitor flags it
every time, at the first divergence, with the witness `balance 990 vs expected 980`. The two correct
configurations pass. The application code that produced all three is byte-for-byte the same.

## Why this is the point

Nothing that inspects the code could find this. Not a review, not a model reading the code, not tests
generated from the code, not a specification distilled from the code, because the code is correct and
identical in all three runs. The fault is not in the code. It is in the environment, and it only
appears under concurrency. The only artifact that catches it is one that watches the running system's
actual data, which is what the monitor does. This is the model-to-production gap made concrete: the
deployed reality diverged from the specification even though the code never did.

Two honest details that make it more useful, not less. First, which invariant you monitor decides
whether you catch it: the floor check alone passed even in the broken run, because each stale write
recorded a balance that was individually above zero; only the ledger-consistency invariant (balance =
initial − cumulative applied) caught the lost updates. A monitor is only as good as the invariant you
give it, the same lesson the distillation blind-spot taught. Second, the full Fineract application
would not break this way, because it guards concurrent loan modification at the application layer with
optimistic version locking and command retry. That is a point in Fineract's favour, and it locates the
real risk precisely: not in a well-written application, but in a deployment where such a guard is
absent, weakened, or, as here, left to a database default that does not provide it.

## Honest scope

This is a real database under real concurrency with a real configuration lever, which is exactly the
locus of the dream, but the repayment logic is a faithful component, not the full Fineract Spring
application. We used the component deliberately: the full app defends against this specific race at the
application layer, so it is both far heavier to stand up and a less clean demonstration of the
environment-level mechanism. The claim this run supports is precise and real: identical, correct
application code, run against a real database, is driven into silent consistency corruption under
concurrent load by a single database isolation setting, and monitoring the live system catches it
deterministically while passing the correctly configured deployments.

## Reproduce

`docker run -d --rm --name allium_pg -e POSTGRES_PASSWORD=pw -e POSTGRES_DB=bank -p 55432:5432
postgres:16`, then `_meta/run_and_monitor.py` (needs `pg8000`), which runs all three configs times
three trials and monitors each with `_meta/ledger.allium`.
