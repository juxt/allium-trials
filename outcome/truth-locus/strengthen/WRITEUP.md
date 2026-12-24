# Strengthening Benefit 4: the lost resolution has teeth, and the mechanism is edit-in-place

2026-09-22. Two follow-on tests that take Benefit 4 from "accreting prose loses the resolution of
silent collisions" to "that loss produces wrong shipped software, and the only reliable defence is a
medium that forces resolution at edit time." Both reuse the truth-locus policy bodies (a scoped tier
exception, then a later general change that silently orphans it, with the resolution recorded only in
the spec).

## Test 1: the loss has teeth (it ships wrong code, confidently)

The original study measured whether a model could answer "what is the current value." A skeptic can
shrug that off as a trivia miss. So here a fresh implementer builds the policy-lookup module the rest
of a banking system would call, from the accreted prose versus from the resolved spec, and writes
tests it is confident in. We then run its code on the silent-collision tiers (ground truth = the
recorded decision) and run its own tests.

| built from | silent-collision values correct | own tests pass | shipped-but-wrong (false confidence) |
|---|---|---|---|
| accreted prose | 23/30 | 5/5 | **5/5 runs** |
| resolved spec | 30/30 | 5/5 | 0/5 runs |

Every prose-built module passed its own tests and still returned the wrong current value for at least
one tier. That is the teeth: not a model failing a question, but a module that computes the wrong fee
or limit for premium or student customers, ships green, and is trusted, because the implementer tested
against its own guess at an ambiguity the prose never resolved. The spec-built modules were correct
every time.

## Test 2: isolate the mechanism, and concede the obvious objection

The obvious objection is that this is just prose kept badly, and a disciplined author who edits in
place would be fine. That objection is correct, and showing it sharpens the claim. We ask the same
"value in force today" question against three renderings of the identical policy.

| rendering | silent-collision accuracy | clarified | recency |
|---|---|---|---|
| spec (resolved fields) | 36/36 = 1.00 | 1.00 | 1.00 |
| prose, well-maintained current-state (edit-in-place, tiers colocated) | 36/36 = 1.00 | 1.00 | 1.00 |
| prose, append-only log | 25/36 = 0.69 | 1.00 | 1.00 |

A well-kept current-state prose document reads exactly as well as the spec. Formality adds nothing to
reading accuracy over prose that has been maintained in place. Only the append-only log loses the
resolution. So the value is not formal-versus-prose; it is edit-in-place-versus-accrete.

## Where formality's value actually is: it enforces the discipline for free

The difference is that the formal medium cannot drift into the append-and-never-reconcile state that
prose falls into at scale, because it structurally enforces one canonical location per fact and flags
contradictions. Two mechanisms, both real in the shipped checker:

```
-- you cannot append a second value for a fact; it is a hard error
observable state premium_fee : Int
observable state premium_fee : Int          ->  error: `premium_fee` is declared more than once

-- append a contradictory rule instead of editing, and the checker flags it
invariant original         means premium_fee = 0
invariant appended_change  means premium_fee = 5   ->  CONTRADICTORY: no schedule satisfies them all
```

Prose has no equivalent of either. Nothing stops a new memo contradicting an old one, and nothing
flags it when it does. So the honest statement of Benefit 4 is: a well-maintained prose body is as
readable as a spec, but the formal medium is what keeps you in the well-maintained state, by refusing
the duplicate declaration and surfacing the contradiction at edit time. The discipline that prose
relies on human diligence to sustain, and loses at scale, the formal medium enforces mechanically.

## The combined claim

Accreting prose loses the resolution of silent collisions (the original study); that lost resolution
ships as confidently-wrong code (Test 1); and the defence is not formality per se but edit-in-place
discipline, which the formal medium enforces structurally while prose only permits it (Test 2).

## Reproduce

`_meta/bodies.py` (three renderings of one policy + structured facts), `_meta/test1_teeth.py`
(implementer arms, needs the `claude` CLI), `_meta/test2_mechanism.py` (three-rendering query). The
enforcement demo is two four-line specs run through `allium analyse`.
