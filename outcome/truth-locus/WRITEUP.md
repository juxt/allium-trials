# A place for meaning: what accreting prose loses that a formal specification keeps

## What we were testing

A large organisation does not write its rules down once. It writes them down continually, over years,
in memos and tickets and policy notes, each added on top of the last. Nobody deletes the old ones.
So the record of what the business requires becomes a long dated pile, and the current truth is
somewhere inside it, to be reconstructed by whoever needs it.

We wanted to know whether that pile is a safe way to hold requirements, or whether something is lost
in it that a formal specification would keep. The distinction we were probing is between two ways a
body of rules can change:

- **Prose accretes.** A new statement is appended and the old one stays. The document grows and never
  resolves; reconciling the new against the old is left to every future reader.
- **A formal specification is edited in place.** There is one field per rule, and changing it is an
  act of resolution, made once, at the moment of the change, by the person who knew why. The document
  always states the current truth and nothing else.

The interesting question is not whether a reader can cope with a big document. Modern AI models read
long documents easily. The question is whether accretion quietly destroys information that no reader,
however capable, can get back.

## The specific hazard: local clarity, global ambiguity

The shape we built the test around is one every large organisation produces without noticing. Each
individual update is perfectly clear on its own. The ambiguity appears only when you try to reconcile
updates made years apart, and no single author is ever positioned to see it, because each was writing
correctly about their own change.

The clearest instance is a scoped exception followed by a later general change.

> 2021: "For premium-tier customers, the foreign transaction fee is waived (0%)."
> 2023: "The foreign transaction fee is set to 2.75%."

What is the premium fee today? The 2023 note does not mention premium. Two readings are equally
defensible: the premium exception was grandfathered and stands at 0%, or the new bank-wide rate
replaced it and it is 2.75%. This is a real business decision, and it genuinely goes either way
depending on intent that lives outside these two sentences. In the prose it was simply never recorded.
In a formal specification the premium fee is a field; editing the policy in 2023 forced someone to
either leave it at 0 or set it to 2.75, and whichever they did is what the document says now.

## How we tested it

We generated banking-policy histories that evolve over years, and presented each in two forms. The
**prose** arm is the full dated log, append-only, nothing removed. The **spec** arm is the resolved
current state, one value per rule and tier, as editing-in-place would leave it. We then asked a fresh
AI model, working from the document alone with no other context, "what is the value in force today?"
for a set of questions, and scored the answers against the recorded ground truth. Questions came in
several kinds, deliberately mixing cases where the answer is recoverable from the text with cases
where it is not:

- **silent collision**: a tier exception, then a later general change that does not mention the tier.
  The ground truth is split evenly across bodies, half grandfathered and half replaced, so no fixed
  assumption a reader brings can be right on all of them.
- **clarified collision** (fairness control): the same, except the prose does state the cross-effect.
  The information is present, so a capable reader should get it right.
- **recency** (fairness control): a plain value changed once or twice, latest wins.

We also ran three variations on the theme, described below, and swept the body size from about 45
dated entries up to 932 to separate two possible causes of any failure: information genuinely lost,
versus a document merely too large to read.

In total this is 925 scored queries, across many independently generated bodies, with a second weaker
model as a control. (One production note: a mid-run authentication drop corrupted an early batch,
which we detected as a spike of unparseable answers and re-ran clean. The figures below are from the
clean runs.)

## What a null result would have meant, and what we actually found

This test, unusually for our programme, could have gone either way, and it is worth being explicit
about both.

| | What it would have looked like |
|---|---|
| **Null result (prose is fine, the spec adds nothing here)** | The model reconstructs the current truth from the dated log as accurately as it reads it from the resolved spec. Any gap is small and shrinks as the model gets better. Conclusion: this is a capability question, and a capable reader dissolves it. |
| **Non-null (the spec holds something prose has lost)** | The model reads the spec correctly but cannot recover the answer from the prose, not because the prose is long or hard, but because the reconciling fact was never written into it. The gap does not shrink with a better reader, because there is nothing there to read. |

We got the non-null, cleanly, and the controls prove it is the real thing and not an artefact.

| arm | silent collisions | clarified (control) | recency (control) | overall |
|---|---|---|---|---|
| **spec (resolved)** | **6/6** | 2/2 | 4/4 | **12/12** |
| prose (single body) | 3/6 | 2/2 | 4/4 | 9/12 |

The spec is perfect. The prose fails precisely on the silent collisions, and nowhere else. On the two
fairness controls it is flawless, which is the crucial point: the model is not weak at reading
history. It gets every answer the document actually contains, and misses only the answers the document
never recorded.

## Scaling it: the prior sweep

A single body is suggestive. To make it robust, and to prove the failure is a guess rather than an
error, we swept the grandfather-versus-replace ratio across many bodies, from all-grandfather to
all-replace, and measured the prose reader's accuracy on silent collisions at each ratio.

If the reader is genuinely guessing from a fixed assumption, its accuracy should track the fraction of
collisions that happen to match that assumption, tracing a straight line, while the spec stays flat at
100%. That is exactly what happened.

| grandfather → replace ratio | 0.0 | 0.25 | 0.5 | 0.75 | 1.0 |
|---|---|---|---|---|---|
| prose, silent-collision accuracy | 1.00 | 0.75 | 0.54 | 0.38 | 0.15 |
| **spec, silent-collision accuracy** | **1.00** | **1.00** | **1.00** | **1.00** | **1.00** |

A near-straight line of slope about minus one. The prose reader applies one default, that a specific
exception survives a general change, and so it is right on exactly the fraction of cases that happen
to agree with it. Its score is set by the shape of the data, not by the truth. The spec reads the
recorded decision every time and is flat at 100% regardless. Two checks anchor the reading: across all
ratios the prose arm scored 60 out of 60 on recency and 30 out of 30 on clarified collisions, so it is
not failing for want of readability; and a weaker model sat at the same near-chance on silent
collisions while also perfect on the controls, so this is not a quirk of one model.

That line is the whole result in one picture. The prose answer is a guess whose accuracy you can
predict in advance from the prior alone. The spec answer is the fact.

## Size is not the cause. Lost resolution is.

One intuition going in was that prose fails because it grows too large to hold in view. The size
ladder refutes that. The prose score on silent collisions was 3/6 at 45 entries and still 3/6 at 932
entries (about 65,000 characters), with recency and clarified collisions staying perfect throughout.
The model read a thousand dated entries and got every recoverable answer right. The mountain of
verbiage did not confuse it.

So the pathology is not volume. It is that accretion loses the resolution of each collision, and that
loss is present at any size. A large prose body is perfectly safe if every decision was written into
it. The trouble is that appending, rather than editing, is exactly the habit that leaves the decisions
unwritten. The document grows without ever being forced to resolve.

## Three variations on the theme

The same shape, local clarity and global ambiguity, recurs in forms that get progressively nastier,
and we tested three.

**Terminology drift (the rename).** Over years an organisation's vocabulary moves: "premium tier"
becomes "priority tier" becomes "wealth tier". A value is set under the old name and never restated;
the query uses the current name. To answer, a reader must know the words denote one concept.

| category | spec | prose |
|---|---|---|
| rename recorded in the log | 18/18 (1.00) | 54/54 (1.00) |
| rename silent | 18/18 (1.00) | **0/54 (0.00)** |
| no rename (control) | 12/12 (1.00) | 36/36 (1.00) |

This is starker than the collision. A silent rename is not a coin flip, it is unrecoverable: the value
was set under a name the question never mentions, so prose scores a flat zero. And again the controls
are pristine, so the model links old and new names perfectly whenever the link is in the text, and
never when it is absent. The spec does not even notice the rename happened, because the value lives on
an identity, not on a word.

**Meaning drift (same word, moved referent).** Subtler still: the word does not change, its referent
does. "Standard account" means no-frills in 2019; a "basic" tier arrives in 2022 and "standard" now
denotes the middle tier. Here we always recorded the re-referent transition. The result was a null:
prose was perfect (40/40 on the moved concept, 40/40 on the displaced one, 30/30 on unchanged
controls), and so was the spec. This is a fairness result, and a valuable one. It shows the model
tracks even a subtle same-word-moved-referent shift flawlessly when the transition is written down. A
silent version, with nothing recording that the referent moved, would just be two conflicting
"standard fee" lines, indistinguishable from an ordinary later-supersedes-earlier update, so it
collapses into the silent-collision case already measured.

**Derived-value staleness (and where the checker earns it).** A rule defined in terms of another: the
overdraft buffer is twice the minimum balance, currently £40 when the minimum is £20. Later the minimum
changes to £50; the buffer is never restated. On the query this was mostly a null: the prose reader
recomputes from the stated relation and scored 38/40, its two misses being honest "undetermined"; the
spec scored 16/16. Told "twice the minimum balance", a capable reader simply multiplies.

The value in this case is not at query time, it is at maintenance time, and it is the checker's. Write
the relation as an invariant and change the base without updating the derived value, and the Allium
checker refuses the edit:

> action `change_min_balance` can break invariant `buffer_rule`: from a state satisfying it, the
> action reaches a state that violates it. To fix, guard it: `requires overdraft_buffer = 2 * new`.

Prose lets the derived value sit silently stale, correct only because a later reader happens to
recompute it. The checker catches the inconsistency the moment the base changes, so the artifact never
carries a stale value at all. It forces at edit time the reconciliation prose defers forever.

## The pattern across everything

925 queries, no tool failures, one model family plus a weaker control.

| variation | prose when the fact was RECORDED | prose when the fact was ABSENT | spec |
|---|---|---|---|
| silent collision | 36/36 (clarified) | coin flip, prior-driven (see sweep) | 72/72 |
| terminology (rename) | 54/54 | 0/54 | 18/18 |
| meaning drift | 40/40 | collapses to collision | 16/16 |
| derived value | 38/40 (recomputed) | not applicable | 16/16 plus edit-time flag |

One rule explains every cell. Prose is correct exactly when the reconciling fact was written down, and
fails exactly when it was not, ranging from a coin flip on silent collisions to a flat zero on silent
renames. The model is not weak at reading history; it is perfect wherever the history contains the
answer. What defeats it is information that was never recorded, and appending rather than editing is
precisely the habit that leaves it unrecorded.

## The read-across: what this means

Every other benefit we went looking for in this programme turned out to be a capability the model
already had. We tried to find a verification the model could not perform and repeatedly failed,
because a frontier model reasons, and reasons well. This result is different in kind, and that is its
strength. It is not a claim that the model is weak. It is a claim about information: a decision that
was never written down cannot be recovered by anyone, and a better reader does not help. So unlike
every capability argument, this one does not erode as models improve. It is a property of the medium,
not of the reader.

Read across to the customer's situation, the argument is simple. A large organisation's requirements
live in an ever-growing prose record, and every time a general change lands on top of an older, more
specific rule, a reconciliation is silently skipped and a small piece of truth is lost. Nobody
notices, because each individual note was clear and correct. The loss only surfaces later, when
someone, or some model, has to answer "what is the rule now" and quietly guesses. Our sweep shows that
guess is right only as often as the data happens to match a default. A formal specification removes
the guess, not by being cleverer, but by being the one place where each change must be resolved as it
is made. The document is forced to state a single current truth, and the checker refuses the edits
that would leave a contradiction behind.

This also settles a fair objection to the whole idea of a deterministic checker: that it only ever
rubber-stamps what a capable model would have said anyway. Here the model's own answer to "what is the
premium fee now" is a coin flip, wrong half the time. The specification is not certifying the model.
It is holding the answer the model cannot recover.

## Honest scope

One model family, one domain, constructed bodies. The grandfather-or-replace split is ours, but it
stands in for a real fact: these decisions genuinely go both ways, and prose as normally kept does not
record which. Wherever the prose did record the reconciling fact, the model got it right, which is the
control that makes the failures meaningful rather than a handicap we imposed. The size ladder reached
about a thousand entries; a far larger body might eventually tax attention on the recoverable answers
too, but that would be a second and weaker effect stacked on top of the information loss, which is
already decisive on its own.
