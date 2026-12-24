# Watching the running system: does a specification catch faults after the code is built?

## What we were testing

A specification is usually thought of as a design-time thing: you write down what the system must do,
and you check the design or the code against it before shipping. Allium can also do something less
usual. The same specification can be compiled into a monitor that watches the running system's actual
behaviour and reports, on the real execution, whether the rules still hold. One artifact, three uses:
check the design, generate the tests, and monitor production, with nothing hand-copied between them so
they cannot drift apart.

We wanted to measure how good that monitor is at scale, and, more importantly, to be honest about a
hard question it raises.

## The hard question, faced squarely

If you build your code from an Allium specification, the code starts out matching the specification.
If you also generate property-based tests from the same specification, those tests check that the code
keeps matching it. So what is left for a runtime monitor to catch? If generation and testing already
cover it, monitoring the running system would be theatre.

The answer is that generation and tests check the specified component in isolation, and the monitor
checks the deployed system. Those are not the same thing, and the difference is exactly where real
incidents happen:

- **The integration layer.** Something has to map the running system's internal state onto the
  vocabulary the specification speaks. That adapter is glue nobody generated. A unit slip, an
  off-by-one, a stale field. The tests exercise the calculation, not the wiring around it.
- **Configuration and environment.** The code is correct and its tests pass in the build pipeline,
  but production is deployed with a different rounding rule, a different currency scale, or the wrong
  rate table. The code never changed; the running system is still wrong.
- **Unspecified paths.** Admin overrides, manual corrections, emergency fixes. The specification never
  described them, so no test was generated for them, yet they can still break a rule the
  specification does state.
- **Drift after generation.** Generated code is a day-one starting point. People and other tools edit
  the glue around it for months afterwards. The monitor is what keeps the deployed system honest on
  day four hundred.

So the monitor's job is not to find bugs in freshly generated code. It is to guard the gap between the
model and the running reality, the gap that generation and testing structurally cannot reach.

## How we tested it

We used a faithful reproduction of Fineract's progressive loan-schedule calculation as the running
system, with an adapter that emits each repayment period as a line of trace in the specification's
vocabulary. Real Fineract can be traced directly; the reproduction just keeps the benchmark fully
deterministic. We generated a corpus of eighty loans across a grid of principals, interest rates and
terms, and for each one ran Allium's monitor against three invariants distilled from the real Fineract
code: interest accrues on the opening balance, principal is the instalment net of interest, and the
principal repaid over the whole schedule equals the amount lent.

First we monitored every correct schedule, to measure false alarms. Then we injected a taxonomy of
faults, each placed deliberately in one of the four gap areas above, never in the specified
calculation itself, and measured for each fault type how often the monitor caught it, how quickly, and
whether it pointed to the right place.

## What a null would have meant, and what we found

| | |
|---|---|
| **Null (monitoring adds nothing here)** | The monitor either misses the injected faults, or cries wolf on correct schedules, so its verdict carries no information. |
| **Non-null (the monitor is a real gate)** | Correct schedules pass silently, injected faults are caught reliably and quickly with a witness that localises them, and where the monitor cannot catch something there is a principled reason. |

We got the non-null, and the honest boundary that comes with it.

| fault class (all outside the specified calculation) | detection |
|---|---|
| correct schedules (false-alarm check) | 0 false alarms in 80 |
| integration / adapter faults | 320 of 320 (100%) |
| unspecified-path faults (admin waiver, manual correction) | 160 of 160 (100%) |
| post-generation drift (stale cached balance, dropped period) | 160 of 160 (100%) |
| deployment-config faults | 80 of 240 (33%), see below |

Everything that breaks the schedule's internal consistency was caught on every single loan, with no
false alarms on correct ones, and each catch named the offending period and rule. Most faults were
flagged at the first affected period, so a live system would be caught almost at once. A whole dropped
period was caught not at any period but by the conservation rule over the entire schedule, which no
longer added up.

## The honest boundary, which is the most useful part

The configuration class scored only a third, and the two misses are the point, not an embarrassment.

A deployment that rounds to whole pounds instead of pence was caught every time. But a deployment that
truncates instead of rounding to nearest was not caught, and should not be: the difference is
sub-penny per period and the final instalment absorbs it, so the totals still reconcile exactly. A
false alarm there would have been the real fault.

The instructive miss is a wrong interest rate. If production loads the wrong rate table, the resulting
schedule is still internally consistent: interest still equals rate times balance, and principal still
sums to the amount lent. It is a different but self-consistent schedule, and invariants written over
the system's own outputs cannot tell it apart from a correct one. The fix demonstrates a principle we
have seen throughout this programme: to check against an external truth you must record the external
truth. Pin the contract rate into the specification as an external reference, and the same monitor
then catches wrong-rate deployments every time, naming the discrepancy. Invariants over a system's own
outputs catch internal inconsistency; catching a consistent-but-wrong input needs the correct input
written down as a reference.

(A smaller operational lesson also fell out: the numeric tolerance has to match the scale of the thing
being checked. A two-pence tolerance that is right for money makes any two interest rates look equal.)

## The read-across: what this means

The other benefits of a behavioural specification are about getting to correct code: eliciting the
requirements, checking the design, capturing intent that cannot be inferred. This one is different. It
is about staying correct after the code is deployed and the world starts acting on it. Generation and
testing give you a component that matches its specification in the lab. The monitor is the only one of
the three that watches the deployed system, wired into its real adapters, configuration and
operational paths, and reports when reality diverges from the specification. And because it is
compiled from the same specification, its verdict cannot drift from the design-time meaning the way a
separately maintained monitoring rule would.

For a regulated system this is the assurance that matters most: not "the code was correct when we
built it" but "the running system is still behaving as specified, and here is the trace that proves
it, or the exact point where it stopped." A behavioural specification is the one artifact that gives
you that across all three stages at once.

## Honest scope

One system, one reproduction of it (real Fineract can be traced directly, which is the obvious next
step), a deterministic corpus, and a fault taxonomy we chose. The faults are representative of the
four gap classes rather than exhaustive, and the "detection" measure is whether any invariant fires,
not a full root-cause. The strongest single claim the data supports is narrow and solid: on a real
financial calculation, the monitor caught every internal-consistency fault we could inject across the
integration, unspecified-path and drift classes, on every loan, with zero false alarms and a
localising witness, and where it could not catch a fault there was a principled reason and, for the
external-input case, a demonstrated fix.
