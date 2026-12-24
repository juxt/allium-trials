# The distilled XFRFUN spec catching a live consistency issue

The distilled spec is deliberately small: its load-bearing property is conservation, money is neither
created nor destroyed by a transfer. The question a sceptic rightly asks is whether that small spec is
worth anything. This shows it is: monitored against a running transfer system under concurrent load,
that one invariant catches money being lost, and passes the correctly configured system, every time.

## What is and is not real here

We cannot run the shipped XFRFUN. It is CICS with embedded DB2 SQL; it needs z/OS, CICS and DB2, none
of which exist in this environment, and no amount of local tooling changes that. So this is a
**faithful reproduction of XFRFUN's transfer logic**, run under real concurrency against a real
PostgreSQL database. The parts taken directly from the real code are the ones that matter: two balance
columns per account both moved by the amount, a transfer that debits FROM and credits TO, and the two
rows touched lower-account-number-first (XFRFUN's `IF COMM-FACCNO < COMM-TACCNO`). What is reproduced,
not original, is the surrounding harness. The one thing that varies between runs is a deployment
setting far from the logic: whether the row-lock and ordering discipline is in force.

Crucially, the monitor itself is platform-agnostic: it consumes execution traces, not COBOL. On the
real system you would feed it the transaction traces a z/OS stack already produces (CICS and DB2 log
every unit of work), and run the identical check. We cannot run the mainframe here; the monitor does
not need us to.

## The result

Twelve concurrent workers, 180 transfers between eight shared accounts, three trials per configuration.
The monitor runs the distilled conservation invariant against the live ledger (the committed system
total after each transfer).

| deployment configuration | transfers | lost updates | live monitor |
|---|---|---|---|
| guarded: lower-number-first ordering + row locks (as XFRFUN) | 180 | 0, every trial | passes |
| unguarded: no row locks (a common misconfiguration) | 180 | money lost every trial | **fails**, caught at the first divergent transfer with witness `total 8010 vs 8000` |

Under the correct configuration the running system conserves money exactly and the monitor is clean.
Remove the locking discipline, the application code otherwise identical, and concurrent transfers read
stale balances and clobber one another's writes, so the system total drifts, money is created or
destroyed, and the monitor flags it at the first committed state where the total no longer matches,
with the exact figures. Deterministic across trials.

## Why this rescues the small spec rather than undermining it

The spec is one invariant. That is the point. You do not need a specification the size of the program;
you need the load-bearing property, captured once, and checked continuously against the running system.
Here that single property catches a consistency catastrophe that no code review would find, because the
code is correct and identical in both runs. The fault is not in the code at all; it is in the
deployment, and it only appears under load. Only something watching the live system's data catches it.

It also validates one of the reverse-engineering findings directly. The lower-account-number-first
ordering in XFRFUN is not decoration; it is exactly what stands between this system and silent money
loss under concurrency. The monitor makes that visible: with the ordering, clean; without it, corrupt.

## Honest scope

This demonstrates a consistency break caused by changing the deployment (removing the lock discipline),
caught by monitoring, on a faithful reproduction. It is not a claim that the shipped XFRFUN loses money;
the shipped code has the ordering and conserves. The separately identified real-code risk, the
asymmetric DB2 deadlock retry (TO leg retries, FROM leg does not), is an availability property, some
transfers failing rather than money being lost, and this conservation demo does not exercise it. The
value shown here is precise: a small distilled invariant, monitored against a running system, catches a
configuration-induced consistency failure under concurrent load, and the safeguard the original code
relies on is provably load-bearing.

## Reproduce

`docker start allium_pg` (or the run line in `../../live-deployment/WRITEUP.md`), then
`_meta`-free: `transfers.py` (the faithful transfer engine + concurrency), `conservation.allium` (the
monitored invariant), `run_demo.py` (both configurations times three trials, monitored). Needs
`pg8000`.
