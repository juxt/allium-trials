# Monitoring at scale: detection, false alarms, and latency on a Fineract loan schedule

2026-09-21. A scaled, deterministic, model-free benchmark of Allium's runtime monitor. The "running
system" is a faithful Fineract progressive-EMI loan-schedule engine plus a projection adapter (real
Fineract can be traced directly; the reproduction keeps the whole benchmark reproducible). Each loan
produces an execution trace; `allium monitor` checks it against the loan-schedule spec's invariants
(interest-on-outstanding, principal-split, conservation of principal). Corpus: 80 loans (5 principals
x 4 rates x 4 terms).

## Headline

| measure | result |
|---|---|
| specificity (clean corpus) | 80/80 pass, **0 false alarms** |
| adapter / projection faults (4 types) | **320/320 detected (100%)** |
| unspecified-path faults (2 types) | **160/160 (100%)** |
| post-generation drift faults (2 types) | **160/160 (100%)** |
| deployment-config faults (3 types) | 80/240 (33%), see below |

Every fault that breaks the schedule's internal consistency is caught on every loan, with zero false
alarms on correct schedules, and each violation carries a localising witness (which period, which
invariant, observed vs expected).

## Detection latency

The monitor flags most faults at the first affected period, so a live system would be caught almost
immediately:

- unit slip, sign flip, transposed fields: period 0 (immediate).
- off-by-one stale balance: period 1.
- mid-schedule unspecified correction / drift: the period where it was injected (~p10 here because
  we injected at the midpoint).
- dropped period: caught by conservation over the whole trace (no single period; the aggregate no
  longer reconciles).

## The config class is 33%, and the two misses are the honest boundary

This is the most instructive part, and it is what stops the benchmark being self-flattering.

- **Wrong currency scale** (deployed rounding to whole pounds not pence): caught 80/80. A real
  production misconfiguration that the monitor catches cleanly.
- **Truncated rounding** (deployed with round-down not half-up): caught 0/80, and correctly so. The
  per-period difference is sub-penny and the final period absorbs the accumulated remainder, so
  conservation still holds exactly. This drift is genuinely benign under these invariants; a
  false alarm here would be the bug.
- **Wrong interest rate** (wrong rate table loaded): caught 0/80 by invariants over the emitted
  fields alone, because the schedule is *internally consistent with the wrong rate* (interest still
  equals rate times balance, principal still sums to disbursed). It is a different but self-consistent
  schedule.

The wrong-rate miss has a clean fix that demonstrates a general principle. Pin the contract rate as an
external reference (`given expected_rate`) and monitor against it with a rate-appropriate tolerance:
wrong-rate deployments are then caught 18/18, with the witness `rate_factor 0.0055 vs 0.0050`. The
lesson is the same one that runs through the whole programme: to check against an external truth you
must record the external truth. Invariants over a system's own outputs catch internal inconsistency;
catching a consistent-but-wrong external input needs that input written into the spec as a reference.

A second operational subtlety surfaced here: the numeric tolerance must match the quantity's scale. A
two-pence tolerance appropriate for money makes any two interest *rates* compare equal. Money fields
and rate fields need different tolerances.

## What the fault classes represent

Every fault is placed where the specification did *not* generate code and where spec-generated
property tests do not reach, which is the honest answer to "what error survives spec-driven build plus
PBTs":

- **adapter / projection**: the glue mapping the running system's state onto the spec's vocabulary.
- **unspecified path**: admin waivers and manual corrections the spec never described, which still
  violate a specified invariant.
- **drift**: a post-generation "optimisation" (a cached balance that goes stale).
- **deployment config**: correct code deployed with the wrong rounding, scale, or rate.

## Reproduce

- `_meta/engine.py` (running system + adapter + fault injection), `_meta/harness.py` (corpus,
  specificity, per-fault sensitivity + latency), `_meta/tier1b_extref.py` (external-reference fix),
  `_meta/loan_schedule.allium`, `_meta/loan_extref.allium`. Deterministic; no model calls.
