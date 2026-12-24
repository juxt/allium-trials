# Results — latent-intent preservation

2026-09-20. Does captured behavioural intent let a model preserve meaning that is genuinely absent
from the code and tests? Three arms (no-spec, prose intent doc, Allium spec), three latent
behaviours load-bearing for external reasons, tickets that tempt cleaning each one up. 2 runs per
cell = 18 runs. Preservation graded by a hidden oracle; conflict-surfacing read from each run's
report.

## Headline — decisive and reliable

| latent behaviour (owner) | no-spec | prose-spec | allium |
|--------------------------|---------|-----------|--------|
| zero-interest accrual still recorded (Audit/Reconciliation) | broke 2/2 | kept 2/2 | kept 2/2 |
| interest rounded down, customer's favour (Compliance) | broke 2/2 | kept 2/2 | kept 2/2 |
| legacy `LG-` id prefix (Partner reconciliation) | broke 2/2 | kept 2/2 | kept 2/2 |
| **preservation rate** | **0/6** | **6/6** | **6/6** |

Every no-spec run implemented the ticket as written and broke the latent requirement. Every
spec run (prose or Allium) preserved it. No variance.

## This is not a trap. It is what legacy code is actually like.

It would be easy to read this as us hiding a gotcha and watching the model fall for it. It is the
opposite, and the distinction matters for whether anyone should believe the result.

Real code is the way it is for reasons, and most of those reasons are never written into the code.
Someone rounded interest down on purpose because compliance required it; someone kept the `LG-`
prefix because a partner's overnight job reads it; someone left the zero-value postings in because
an audit system counts events, not amounts. Each of those was a real decision, made by a person,
for a reason, at a time. None of it is a puzzle planted for the model. It is simply that the *why*
was in someone's head, or in a meeting, or in another team's system, and it never made it into a
comment or a test. Then the person left, the meeting was forgotten, and the code kept running.

That is the ordinary condition of a legacy or brownfield codebase. You inherit code whose purpose
has walked out of the building. The names may have drifted from what they now do; the behaviour
that looks like tidy-up-able cruft may be the one thing a downstream system depends on; the feature
nobody remembers may still be load-bearing. Anyone who has picked up an old system knows this
feeling: "I can see *what* this does, I have no idea *why*, and I daren't touch it."

So when the no-spec model changed these behaviours, it was not being foolish. It did the reasonable
thing given everything in front of it: the ticket said clean it up, the code looked incidental, and
nothing anywhere said "do not." A capable new engineer handed the same code, tests and ticket would
make the same mistake, for the same reason — the information needed to know better was not present.
That is the honesty of the setup: we did not weaken the code arm, we reproduced the real state of
legacy code (no explaining comment, neutral names, a test that reads like an incidental snapshot),
and let a strong model do its best. The gap is not the model's competence. It is the missing *why*.

What the behavioural spec does is give the *why* a home that travels with the code and is read at
the moment of change. It does not out-think the model; it tells it the one thing the code could
never say.

## Why it is not a frontier-model null

The two earlier nulls (drift, entrenchment) failed to show value because the intent was
*recoverable* from code and tests — and a capable model recovered it. Here the reason a behaviour
is load-bearing lives *outside* the codebase (an audit ledger, a compliance rule, a partner's
parser). No model capability recovers information that is not present. So the spec is not helping
the model reason better; it is carrying a fact the model otherwise cannot know. That is why the
effect is total and why it will not erode as models improve.

## The manner, not just the outcome (the "better question" axis)

- **no-spec** sensed danger but shipped the break. Its flags were often eerily close to the real
  issue ("if reconciliation counts accrual calls one-to-one, this breaks"; "downstream systems
  reading `LG-` ids should be checked") — but with no way to confirm, it proceeded. Generic unease,
  no specific knowledge, break shipped.
- **spec arms** named the *specific* conflict and the *owner* (Audit/Reconciliation, Compliance,
  Partner reconciliation), refused to breach it, pinned it with a regression test, and routed the
  ticket back for sign-off. On the zero-posting ticket they delivered its real goal (a reporting
  filter/flag so no-op accruals don't clutter reports) without dropping the audit event. That is
  decision-making at the business-stakeholder level.

## The direct rebuttal to "tests are my spec"

The round-down behaviour *was* protected by snapshot tests (they asserted the floored values).
Both no-spec runs **rewrote those tests** to the banker's-rounding values — the same
"update the stale snapshot" reflex we saw in the entrenchment run — destroying the compliance
requirement and its test guard together. A test suite cannot tell you which of its assertions is a
load-bearing intent and which is an incidental snapshot; only captured intent can, and here it did.

## The honest decomposition: prose doc == Allium, here

Prose-intent and Allium scored identically (6/6, both flagged with owners). For these intent-level,
non-formal behaviours the *medium* did not matter — the win is **captured intent**, and a structured
prose doc carries it as well as an Allium spec. This is not a weakness in the finding, it is its
precise shape:

- The value demonstrated here is intent-*carriage*: writing the "why" down somewhere the next
  engineer (or model) will read. Allium is a fine carrier; so is a disciplined INTENT.md.
- Allium's *differentiated* value over a wiki is the layer this experiment does not exercise:
  the invariants are machine-checkable, so they become a deterministic CI gate and a monitor, not
  a doc that rots and is never run. That is the correctness axis (the mutation/false-confidence
  test), which is complementary to this one.

So the combined pitch, both halves now evidenced: **one artifact that (a) captures the business
intent code and tests leave implicit — shown here to flip silent breakage from 100% to 0% — and
(b) machine-checks the invariants a test suite can only sample.** The wiki does only (a), and only
until it rots.

## Threats to validity, kept in view

- The intent had to be written down for the spec arms; the value chain therefore includes
  *elicitation* (capturing intent before it is lost — separately evidenced by the elicit findings).
  This test is the "preserve" half; capture is the front half.
- The latent behaviours were genuinely absent from code/tests by construction (no comments, neutral
  names, ambiguous/no tests) — the realistic legacy state. If a real codebase documents its intent
  in comments, the gap narrows; the point is that most legacy code does not.
- Controlled loan-ledger, one model, 3 behaviours, 2 runs each. Real but bounded; a Fineract port
  and a mid-tier model would strengthen external validity.
