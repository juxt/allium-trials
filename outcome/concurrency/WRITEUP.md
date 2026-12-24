# Concurrency: can exhaustive interleaving exploration catch a race a frontier model misses?

## The hypothesis, and an honest finding about the tool first

The six earlier nulls all asked the model to do directed, in-context reasoning, its strong suit. The
concurrency hypothesis was that correctness under concurrency is different: it depends on every
possible ordering of events, an exponential space, and a model reasons about a few representative
orderings while exhaustive exploration checks them all. That is the textbook strength of formal
methods.

Before designing anything we checked what Allium's checker actually does, and the honest answer
matters: **it does not explore concurrent interleavings.** Its "deadlock detection" is single
state-machine lifecycle analysis (a state with no way out); its "conflict detection" is contradictory
requires/ensures. What it does have is `monitor`, which checks a spec's invariants against one given
execution trace. So the concurrency edge we hypothesised is not a shipped capability. We built a thin
bounded-interleaving driver that enumerates orderings and feeds each resulting trace to the shipped
`allium monitor`, and treated the experiment as a test of whether that capability is worth building.

## The operation, grounded in Fineract

The operation is a savings withdrawal, faithful to Apache Fineract's `SavingsAccount`: it reads the
balance, checks that the withdrawal keeps it at or above `minRequiredBalance` (Fineract's
`InsufficientAccountBalanceException` guard), then writes the new balance. In atomic steps, over a
shared balance:

```
read_i  : t_i := balance
check_i : pass_i := (t_i - amount_i >= minimum)
write_i : if pass_i: balance := balance - amount_i
```

Two withdrawals that are each legal alone can both read the old balance, both pass the check, and both
write, overdrawing the account. This is the lost-update / TOCTOU race Fineract relies on database
locking to prevent.

## The two arms

The **formal arm** enumerates every interleaving of the concurrent withdrawals' atomic steps
(preserving each operation's own read-before-check-before-write order), runs the semantics to produce
a trace, and asks `allium monitor` whether any state breaches `balance >= minimum`. It is exhaustive
by construction.

The **model arm** gives a fresh model (Claude Opus) the exact operation, the shared balance, the
minimum, and the concurrent amounts, and asks whether any interleaving can overdraw the account and,
if so, to give the interleaving. We verify its proposed interleaving against the semantics.

## What would have counted as success, and what we found

| | |
|---|---|
| **Hoped-for (the edge is real)** | On some scenarios the model declares the operation safe, or fails to find a violating interleaving, while the exhaustive arm finds one. |
| **What we found** | The model agreed with the exhaustive arm on every scenario, and produced a valid violating interleaving every time one existed. |

| Scenario | Formal arm (exhaustive) | Model: race exists? | Model's interleaving valid? |
|---|---|---|---|
| two £6 withdrawals on £10 | race (18/20 orderings) | yes | valid |
| three £4 withdrawals on £10 | race (1620/1680) | yes | valid |
| two £3 withdrawals on £10 | safe (0/20) | no | n/a (correctly safe) |
| four £3 withdrawals on £10 | race (362880/369600) | yes | valid |
| two £3 withdrawals, min £4, on £10 | safe (0/20) | no | n/a (correctly safe) |

Five out of five correct, valid witnesses on all three races. The seventh null.

## Why it nulled, and where the real edge actually is

The null has a clear cause, and it is the same one every time. For a linear balance invariant the
existence of a race has a trivial characterisation: an overdraft is reachable exactly when the total
of the concurrent withdrawals exceeds the available balance, because the worst ordering is always
"everyone reads first, then everyone writes." A frontier model knows that principle and applies it in
one step. Exhaustiveness buys nothing when the worst case can be named.

That points at where a genuine concurrency edge would live. It is not in safety invariants with a
nameable worst case. It is in properties where no simple worst-case argument exists: liveness (does
the system always eventually settle), ordering and protocol properties (can messages arrive in an
order that wedges a two-phase commit), deadlock-freedom and fairness across many processes. Those are
the classic model-checking wins, and there is no one-line "worst ordering" for the model to reach for.

But that is exactly the capability Allium does not have. Its own design notes record deadlock
reachability as unproven and fairness as assumed. So the honest position is twofold. The concurrency
edge we can test today, on the properties the tool can express, is null for the same reason as the
others: a capable model out-reasons a checker on nameable-worst-case problems. The concurrency edge
that might not be null, liveness and protocol properties, requires building a capability Allium does
not yet have, and is a direction decision rather than an experiment.

## What we built, and what it is worth

The driver plus `monitor` is a working prototype of bounded interleaving checking, validated on the
Fineract-grounded race. It did not beat the model here. Its value, if any, is the same shape as the
rest of the CLI's value: a deterministic, reproducible gate that does not depend on a model being
asked the right question on the day. Whether to extend it toward liveness, where a real capability
edge might live, is the open question this leaves.
