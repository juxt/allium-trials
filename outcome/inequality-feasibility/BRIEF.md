# Brief — Test 3: linear-inequality infeasibility (the capability frontier)

## Why this test, specifically
Test 1 was a null: a frontier model finds equality contradictions (even 5-hop transitive ones
across 200 requirements) because they reduce to union-find, an algorithm the model emulates
exactly. Linear INEQUALITIES are the first class with no such shortcut. A set of linear
inequalities can be jointly INFEASIBLE with no single pair — or even no single chain — in conflict;
the infeasibility emerges only from a weighted SUM of several constraints (Farkas' lemma: a
non-negative combination that reduces to 0 <= -1). You cannot see it by tracing references. You
have to search the feasible region — simplex / Fourier-Motzkin — which is precisely what an LRA
solver does and what ad-hoc reasoning should struggle to do reliably as the combination deepens.

This is the axis where formality should finally separate from model reasoning. It also matters:
jointly-infeasible budget, exposure, or rate constraints are real, expensive policy bugs no reviewer
spots by eye.

## The archetype (why no pair or chain reveals it)
    x + y <= 10
    x + z <= 10
    y + z <= 10
    x + y + z >= 16
Jointly infeasible: summing the first three gives x+y+z <= 15, contradicting >= 16. No pair
conflicts; the witness is the weighted sum (1/2,1/2,1/2,1) of all four. The minimal infeasible
subset (IIS) is all four. Scale this: more variables, larger pairwise-cap cliques, an aggregate
floor set just above what the caps permit.

## Vehicle
A lending / treasury policy corpus (same world as Test 1): capital-exposure allocation.
"The <A> book plus the <B> book must not exceed <cap>." (pairwise exposure caps)
"Total lending across all books must be at least <floor>." (aggregate target)
plus many satisfiable single-book bounds as decoys. The infeasibility is an aggregate floor that
the pairwise caps cannot jointly support — a genuine, subtle, real policy inconsistency.

## Dials
- **Combination depth k** — the number of constraints that must be summed to witness infeasibility
  (2 = a pair, trivial; 3, 4, 5+ = must combine that many). This is the difficulty knob.
- **Scale N** — total constraints / variables, with the k-constraint infeasible subset embedded
  among feasible decoys so the subset can't be brute-forced.

## Arms
- **checker** — `allium analyse` (LRA). Deterministic; should report infeasible + the IIS, at any k, N.
- **prose model, condition R (reason-only)** — a capable model reviews the document and must decide
  feasibility BY REASONING. It may NOT write or run code or call a solver. This is the pure probe of
  the model's own capability. (Enforce via instruction + transcript check; or a no-code agent.)
- **prose model, condition T (tools allowed)** — the same model MAY write and run code. Prediction:
  it will reach for a solver (scipy.linprog / its own Fourier-Motzkin). If R degrades while T stays
  high, that is itself the headline: for this class even the model needs a solver — which is exactly
  what a formal spec bakes in.

## Measures
- Detection rate (infeasible vs feasible) and IIS-identification accuracy (does it name the minimal
  infeasible subset, not a superset or the wrong constraints), across runs, as a function of (k, N).
- Reliability/determinism across runs (the model may vary; the checker does not).
- The curve to watch: condition-R accuracy vs k (and vs N). Prediction: R holds at k=2, degrades as k
  grows and as decoys grow; the checker stays flat at 100%; T stays high but only by solver-calling.

## Pre-registered prediction and honest scope
- Prediction: this is where the model's reasoning finally breaks — R accuracy falls with depth/scale
  while the checker is unaffected. If instead R stays high even at k=5, N=200, that is a strong,
  honest statement about the model and we report it plainly (and it still leaves formality the
  economics/determinism win from Test 1, plus condition T's "the model resorts to a solver").
- **Step 0 (validate the instrument):** confirm `allium analyse` actually reports infeasibility of a
  pure-inequality system and its IIS on the archetype above BEFORE running arms. Test 1's checker
  handled equalities; the LRA/simplex path for inequality IIS must be confirmed (and fixed first if
  it is a gap, as with the earlier arith-param fix).
- The checker covers its LRA fragment; nonlinear constraints are out and equal across arms.
- Condition T's "the model uses a solver" is a feature of the finding, not a confound, as long as we
  report R and T separately and do not conflate them.
