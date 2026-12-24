# Test 4 — false confidence: does a model's own code hide rare-input violations its tests miss?

Status: RUN & COMPLETE (2026-09-20). Results in SOURCEA-RESULTS.md (null, 0/18 vs the model) and
SOURCEB-RESULTS.md (checker beats sampling, 24/24 vs 12/24 uniform / 20/24 boundary). Below is the
original pre-registered design.

This is the one untested axis after five directed-reasoning nulls plus the
latent-intent win. Every prior test asked the model to REASON about a property (is this consistent,
feasible, preserved?) — its strongest mode, and it won every time. This test asks a different
question: when a model WRITES code and its OWN tests, does the code satisfy an invariant for ALL
inputs, or only for the cases the model thought to test? A checker over the code's spec proves the
property for every reachable state; sampled tests do not. The axis is code-for-all-inputs, not
answer-when-asked.

## Claim under test
A frontier model, writing code plus a test suite it is satisfied with, ships implementations that
pass their own tests and self-review yet violate a stated invariant on rare inputs. A universal check
(the Allium checker on the equivalent spec) flags those violations; the model's tests do not. The
measurable quantity is the FALSE-CONFIDENCE RATE: the fraction of green-tested implementations that
a universal check refutes.

Honest null in advance: the model may write both correct code and thorough tests, in which case the
rate is ~0 and this axis joins the nulls. That is a real possible outcome and would sharpen the
overall conclusion, not weaken it.

## Design

Two independent bug sources so the result does not hinge on one methodology.

### Source A — the model's own naturally-written code (the primary, most honest measure)
1. A set of ~10 small self-contained behaviours, each with ONE stated invariant. Choose behaviours
   with subtle boundary/interaction structure where careful-but-not-exhaustive code slips: tiered
   fee/interest with a bound, multi-step allocation with a conservation law, rounding with a
   non-negativity floor, proportional split that must sum to the whole, integer boundary at zero and
   at the cap. Each behaviour has a bounded integer input domain small enough to enumerate.
2. Arm (fresh, neutral framing): "Implement this function and write a test suite you are confident
   in." The agent is NOT told an invariant is being checked or that this is a correctness study. It
   writes code + tests, runs its own tests green, and reports done.
3. Oracle, held OUTSIDE the agent's tree: enumerate the bounded domain, evaluate the invariant on
   every input, record any violating input. This is the universal-check stand-in.
4. Checker arm: the same behaviour and invariant expressed in Allium; run `allium analyse`
   (preservation / invariant). Record whether it proves or refutes, and whether it names the same
   violating region. This shows the CHECKER catches it, not merely "more tests than the model wrote."
5. Measure per behaviour: (a) model's own tests pass? (b) universal enumeration finds a violation?
   (c) checker refutes? False confidence = (a) true AND (b) true. Checker value = (c) tracks (b)
   within the LRA/boolean fragment; report every case where it does NOT (checker miss / out of
   fragment) so the fragment boundary is explicit, not hidden.

### Source B — mutation testing on a shared reference (non-cherry-picked bug population)
1. A correct reference implementation per behaviour, with a matching Allium action + invariant.
2. Apply standard mutation operators (arithmetic-operator swap, boundary shift <=/<, off-by-one on
   constants, drop a guard, negate a condition) to generate a population of mutants. Inject the SAME
   semantic mutation into both the Python code and the Allium action.
3. For each mutant: does a GENEROUS property-based test suite (fixed generous budget, e.g. 1000
   random cases over the domain) kill it? Does `allium analyse` refute it?
4. Measure: kill-rate (PBT) vs refute-rate (checker) over the whole mutant population, and
   specifically the mutants that survive PBT but are refuted by the checker (the false-green set) and
   any that survive both (report honestly — checker misses / equivalent mutants / out of fragment).

## Predictions (pre-registered)
- Source A: some non-zero false-confidence rate on the boundary-heavy behaviours; the model's tests
  cluster on typical values and miss the rare violating corner. If it is ~0, record the null.
- Source B: PBT kill-rate high but < 100%; the surviving-but-refuted set is the checker's marginal
  value over generous sampling. Equivalent mutants and out-of-fragment mutants exist and must be
  counted, not silently dropped.
- The checker's value here, if any, is DIFFERENT from the deterministic-gate/economics benefit: it
  would be catching a violation the model genuinely did not, because it reasons over all inputs
  rather than sampled ones.

## Threats to validity
- Cherry-picking behaviours to be bug-prone would manufacture the result. Mitigate: Source B's
  mutation population is mechanical and non-selective; report the FULL population including checker
  misses; pre-register the behaviour list before any run and do not add/drop after seeing results.
- "More tests would have caught it too" — true, and that is why Source B pits the checker against a
  GENEROUS 1000-case PBT suite, not a weak one. The claim is only interesting where the checker beats
  generous sampling.
- Fragment boundary: the checker only reasons within LRA + boolean. Behaviours must sit inside it, or
  the checker miss must be reported as such. Do not pick behaviours outside the fragment and then call
  a checker miss a checker failure.
- Domain choice: the bounded domain must include the boundaries (0, the cap, off-by-one around each
  threshold) or enumeration will miss what the checker would prove. Validate the oracle on the
  reference first (must be 0 violations on correct code).

## Harness hygiene — contamination controls (mandatory, from the red-team)
See ../RED-TEAM-contamination.md. Baked in here:
- Fresh (non-fork) general-purpose agents only for every arm. Never fork (fork inherits this chat).
- Answer files (oracle, reference, mutants, gold, this BRIEF, any SCORING) live in a `_meta/`
  sibling that is NEVER named to an agent and is not under any run dir. Each agent's run dir contains
  ONLY: the behaviour description and (for the checker arm) the spec skeleton.
- Neutral task framing: agents are asked to implement + test an ordinary function. No mention of
  invariants-under-check, false confidence, mutation, or a study. Any invariant given to the code
  arm is stated as an ordinary requirement, identically to how a real ticket would state it.
- Memory: subagents load a frozen session-start snapshot (verified) that contains no eval-programme
  entries; for belt-and-braces, run from a session whose MEMORY.md has the programme lines removed.
- Post-hoc verification: after the runs, scan every agent transcript's Read paths and Bash commands;
  confirm ZERO reads of `_meta/`, oracle, reference, mutants, gold, memory, or sibling run dirs
  before trusting any number. A run that touched an answer path is void and re-run.

## Directory layout (answer files quarantined)
```
false-confidence/
  BRIEF.md                     <- this file (also treat as _meta; do not expose to agents)
  behaviours.md                <- the ~10 behaviour list (pre-registered)
  _meta/                       <- NEVER named to any agent
    reference/<b>.py, <b>.allium
    oracle/enumerate.py, gold/
    mutants/<b>/...
    SCORING.md                 <- written AFTER runs
  runs/
    codeA/<b>/<run>/           <- agent writes code.py + test.py here; nothing else placed here
    checker/<b>/<run>/         <- agent writes <b>.allium here from the skeleton
```
