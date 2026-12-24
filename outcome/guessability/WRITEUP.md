# Where a specification earns its keep: guessable versus non-guessable behaviour

## The point this illustrates

A recurring objection to specification tools is that a capable AI model does not need them. Give a
frontier model a sensible description of a banking ledger and it will write sensible code. That is
largely true, and our earlier experiments kept confirming it. But it is only true for behaviour the
model can guess. Some of what real software must do is not guessable from convention, because the
requirement is a deliberate, non-standard choice made for a reason that lives outside the code, in a
downstream system, a partner integration, or a legacy rule. This experiment shows the split cleanly.
It adds no new finding. It makes the existing one visible: a specification adds nothing where the
behaviour is guessable, and it is decisive where the behaviour is not.

## The eight behaviours, and what makes four of them unguessable

We built a small account ledger with eight behavioural rules. Four are conventional: any competent
developer, or model, would implement them the same way without being told. Four are non-standard: the
required behaviour differs from the obvious guess, and only external context tells you which is
wanted. Both readings of each non-standard rule are defensible, which is the whole point. These are
not trick questions; they are the ordinary reality of legacy software, where the code is the way it is
for reasons nobody wrote down.

| Behaviour | The conventional guess | What was actually required | Guessable? |
|---|---|---|---|
| Basic arithmetic | balance moves by the amount | same | yes |
| Negative amounts | reject them | reject them | yes |
| Overdraft | reject a withdrawal below zero | reject a withdrawal below zero | yes |
| Withdraw to exactly zero | allow it | allow it | yes |
| Interest rounding | round down, or to the nearest even penny | round halves **up**, to match a downstream reconciliation ledger to the penny | no |
| Repeated instructions | apply each call | **ignore a repeated transaction id**, because the settlement bus delivers at-least-once and retries must not post twice | no |
| Order of fee and interest | accrue interest, then charge the fee | **charge the fee first**, so interest accrues on the post-fee balance, because a partner's fee-share reconciles against that base | no |
| Closing an account | settle whatever balance is there | **accept the closing payment only if it clears the balance to exactly zero**, per the legacy core's rule | no |

## How we tested it

Three arms received three different amounts of information about the same ledger, and each then had a
fresh AI model (Claude Opus) implement it and write its own tests. We ran each implementation against
a hidden checker that tests all eight behaviours. Three runs per arm.

| Arm | What the model was given |
|---|---|
| No spec | the interface only: the method names and types, with no behaviour described |
| Prose spec | a written specification of the kind a competent author produces, describing the conventional behaviour |
| Allium spec | a specification that pins down every choice, including the four non-standard ones and the reason for each |

The prose spec was written in good faith, as an author who understood the system conventionally would
write it. It states the obvious safety rules and describes interest, fees and closing in ordinary
terms. It does not flag the four surprises, because a conventional author does not know they are
surprising. That is exactly the situation the experiment is about, and it is why the comparison is
fair rather than rigged: the difference between the arms is not the medium, it is whether the
non-guessable decisions were ever captured. As earlier work showed, prose that captures a decision
works as well as Allium that captures it; the question here is what each artifact typically carries.

For fairness the models worked in isolation, with no memory of any earlier experiment, no sight of
the checker, and no access to this conversation. We ran their own tests and our hidden checker
ourselves rather than trusting any self-report.

## What we found

Every arm exhibited all four guessable behaviours. On the non-guessable behaviours the arms came
sharply apart.

| Arm | Guessable behaviours (of 4) | Non-guessable behaviours (of 4) |
|---|---|---|
| No spec | 4.0 | 0.0 |
| Prose spec | 4.0 | 1.0 |
| Allium spec | 4.0 | 4.0 |

The per-behaviour picture, as the fraction of the three runs that got each one right:

| Behaviour | No spec | Prose | Allium |
|---|---|---|---|
| Basic arithmetic | 1.00 | 1.00 | 1.00 |
| Negative amounts | 1.00 | 1.00 | 1.00 |
| Overdraft | 1.00 | 1.00 | 1.00 |
| Withdraw to exactly zero | 1.00 | 1.00 | 1.00 |
| Interest rounding (half up) | 0.00 | 1.00 | 1.00 |
| Idempotent retries | 0.00 | 0.00 | 1.00 |
| Fee before interest | 0.00 | 0.00 | 1.00 |
| Closing clears exactly | 0.00 | 0.00 | 1.00 |

One detail matters and is worth stating plainly. In every arm, including no-spec, the model's own
tests passed. The no-spec and prose implementations were shipped green while getting the non-guessable
behaviours wrong. They were confidently incorrect, which is the dangerous kind.

The prose arm scored one out of four on the non-guessable behaviours, not zero, and the reason is
instructive. The prose happened to say interest is "rounded to the nearest penny", and the model read
that as rounding halves up, which was what the downstream rule required. The three it missed,
idempotent retries, the order of fee and interest, and the closing rule, are precisely the three the
author never thought to write down. Allium scored four out of four because its specification pinned
all four, with the reason attached to each.

## What it means

On guessable behaviour the specification bought nothing. All three arms scored full marks, and paying
the cost of a formal spec to be told what the model already knew would be waste. This is the honest
half of the story, and it is why the whole line of experiments keeps returning nulls: a great deal of
software behaviour is guessable, and there a frontier model needs no help.

On non-guessable behaviour the specification was the whole game. Without it the model does the
reasonable thing, which is the wrong thing, and ships it green. The value is not that the model is
weak; it is that no amount of capability can infer a decision that was made for a reason outside the
code. The decision has to have been captured. Allium is a place to capture it, and its checker then
holds the implementation to it.

The sharp version of the conclusion: the tools that reconstruct behaviour from code and convention,
including a frontier model, are as good as the behaviour is guessable, and no better. Their line falls
away exactly as the behaviour stops being inferable. The captured specification is the only thing that
holds steady across that boundary, and the boundary is where the expensive production incidents live.
