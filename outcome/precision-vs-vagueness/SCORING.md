# Results — Test 2: precision defeats vagueness (formal vs prose authoring)

2026-09-20. Claim under test: writing a formal spec forces the author to decide the edge cases that
prose leaves vague, and those decisions transmit to correct code. Method: a capable model writes
BOTH a prose spec and an Allium spec from the same one-line ticket (early settlement, an edge-case-
rich operation). 3 authors per medium.

## Result — NULL on the precision thesis, settled at the authoring stage

The premise did not hold, and it failed clearly enough that the implementation phase was not needed.

1. **Prose was not vague.** All three prose specs (115-134 lines, ~13 explicit decisions each)
   decided every edge case: idempotency on txn_id, non-open loan, payment sign, discount sign,
   over/under-payment, zero-balance loan, double-entry legs, fail-before-write atomicity. A frontier
   model asked for "a spec precise enough for another engineer to implement correctly" writes a
   thorough, precise spec in prose.
2. **Formality forced no extra precision.** The Allium specs decided the same set of edges, no more.
3. **Both media converged on the same choice.** All 6 specs (3 prose + 3 Allium) independently chose
   EXACT settlement — payment + discount must equal the balance exactly, rejecting both over- and
   under-payment — rather than the "refund the excess" resolution the oracle pre-registered. The
   model has a strong, shared prior on the reasonable reading, regardless of medium.

## The deeper lesson: underspecified edges have no canonical answer

My oracle pre-registered "overpayment -> refund the excess." All six authors chose "settlement is
exact -> reject overpayment," which is at least as defensible (you do not overpay a payoff quote).
The oracle was not ground truth; it was one contestable choice, and the authors unanimously and
reasonably picked another. That is the point: these edges are underspecified precisely BECAUSE there
is no single correct answer. So a spec's value on such edges is not "getting it right" (there is no
right) but **forcing a decision and recording it**, so the implementation is consistent with a stated
intent instead of an implementer's silent ad-hoc guess. Both prose and formal provide that; it is the
same decision-capture value seen in the latent-intent and elicit results, and it is medium-agnostic.

## Cost and friction (an honest mark against formality here)

The Allium authors spent ~41-49k tokens and 2-2.5 min each and hit real grammar friction (the
released binary rejects a named/inline enum type, so `status` had to be modelled as a boolean;
one author iterated through several analyse failures). The prose authors spent ~27k tokens and
under a minute, no friction. For the same decisions, formality cost roughly double and fought the
toolchain. That is a real cost to weigh, separate from any benefit.

## Relationship to the elicit finding

The earlier elicit result (a spec surfaces ~9/10 underspecified decisions vs prose ~5) is not
contradicted; it is refined. The difference is the PROMPT. When the prose author is explicitly asked
for a complete, implementable spec, prose is thorough. The elicit "prose approximately none" was a
weaker prose treatment. So the honest claim is: prose CAN be as precise as formal if you demand it;
the open question is whether teams demand it, and whether the formal artifact's other properties
(machine-checkable, a deterministic gate) are what justify it — not raw authoring precision.

## Bottom line
Formality did not beat prose on authoring precision: a frontier model writes complete, opinionated
specs in either medium, and here they converged on the same choices while formality cost more and
fought the grammar. Combined with Tests 1, drift and entrenchment, the pattern is now very robust:
the spec/checker's model-independent value is (a) carrying information the model cannot have (latent
intent — the one decisive capability win) and (b) the economics of an automatic, deterministic,
sound gate — NOT out-precising or out-reasoning a frontier model at authoring or review time.
