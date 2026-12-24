# Can a checker catch bugs a very capable AI cannot? A plain account

## Why we ran this at all

Much of the world's software is now written, in part, by AI models that are extraordinarily good at
the job. That raises an uncomfortable commercial question for anyone selling a software-correctness
tool. If the programmer rarely makes mistakes, what is the tool for?

We have been trying to answer this honestly rather than hopefully. The tool in question is Allium, a
way of writing down, precisely and in a form a machine can read, what a piece of software must do and
what must always remain true of it. That last part is the heart of it. A bank balance must never fall
below zero. A fee must never exceed the sum it is charged on. A rule of this kind, one that must hold
no matter what, is called an invariant. Allium comes with a checker: a program that reads the
specification and works out, by mathematics rather than by trial, whether the invariant could ever be
broken.

The ordinary way to gain confidence in software is to test it: pick some example inputs, run the
code, check the answer. Testing has one permanent limitation. A test only ever checks the inputs you
thought to choose. If a bug hides on an input nobody tried, the tests pass and everyone goes home
happy. A checker is different in kind: it reasons about every possible input at once, so it cannot be
fooled by a case you failed to imagine. That difference is the whole promise. The question is whether
it still buys you anything when the person writing the code and the tests is a frontier AI model that
is very hard to catch out.

## The specific question, and what would have counted as success

Earlier experiments kept finding that when we ask the model a direct question ("are these
requirements contradictory?", "is this impossible to satisfy?") it answers correctly every time,
unaided. So we turned to the one thing we had not tested, and the place a checker ought to shine.
Writing correct code for every possible input is harder than answering a question. When a model
writes code, it does not silently work through every case; it writes code that looks right and passes
the examples it considered. The prize we were hunting is a bug that survives the model's own testing
because it only bites on a rare input, the kind a checker catches precisely because it never has to
guess that input. We call that false confidence: code that passes its own tests, and would be
shipped, while quietly breaking a rule.

To be clear about what would have vindicated the tool:

| | What it would look like |
|---|---|
| **Hoped-for result (Allium beats even a frontier model)** | The model writes code, its own tests pass, it would ship. Our exhaustive check then finds an input where the code breaks the rule. The checker flags that same break. On some runs, the checker catches what the model could not. |
| **Null result (the model needs no help here)** | The model's code is correct on every input we can throw at it. Its own tests already cover the awkward cases. The checker catches nothing the model missed, because there was nothing to catch. |

## How we tested it, and the three detectors

We ran two halves, because there are two different comparisons worth making.

The **first half** is mechanical, with no AI involved. It sets the checker against testing itself. We
took small, correct banking operations and planted one bug in each. Then we set three detectors on
every planted bug. Naming them plainly:

| Detector | How it works | Does it see the rule? |
|---|---|---|
| Random testing | throws 2,000 randomly chosen inputs at the code from a range up to a million | no |
| Edge-focused testing | throws 2,000 inputs deliberately biased to awkward values: zero, one, the ends of the range, and values near each other | no |
| The checker (`allium analyse`) | proves, by mathematics, whether the rule can ever be broken over all inputs | yes, it is given the rule |

The **second half** is the one that matters, because it pits the checker against a frontier model
rather than against dumb testing. We wrote precise descriptions of six operations, from the trivial
to the genuinely fiddly, each stating the rule that must always hold. We handed each to a fresh AI
model (Claude Opus) and asked it to write both the code and a test suite it was confident in. Then we
checked its code ourselves, against every input in a bounded range, to see whether it had produced
something that passed its own tests yet broke the rule. We were careful about fairness: each model
worked in isolation, with no sight of our answer key, no memory of any earlier experiment, and no
access to the conversation in which we designed the test. We never took the model's word for
anything; we ran its tests ourselves and ran our own exhaustive check ourselves. We confirmed
beforehand that our checking machinery passes known-correct code and does catch the planted bugs, so
that a clean result means what it says.

## What the bugs actually were

Being specific matters, so here are the literal mistakes.

In the first half, the planted bugs were of two kinds. A **fat** bug is wrong across most of the
input range, for example a withdrawal that simply forgets to check the balance, so almost any
withdrawal can overdraw the account. A **thin** bug is wrong on a single sliver of inputs, and the
classic is the off-by-one. The correct guard on a withdrawal reads "allow it if the amount is at most
the balance". The planted version read "allow it if the amount is at most the balance plus one". So
an account holding £5 is allowed to withdraw £6, ending at minus £1, but only ever on that one
alignment where the amount is exactly a penny more than the balance. A second thin bug hid at an
interior value: an account with a required minimum balance of £100, where the off-by-one lets an
account sitting exactly at £100 withdraw £1 and drop to £99. The violating case is the balance being
exactly £100, which is not a round edge like zero or one.

In the second half, the fiddly operations were chosen because they are exactly where developers
slip, and each had a realistic way to go wrong. A **tiered fee**, of the kind where different rates
apply to different bands of the amount, invites the mistake of charging the whole amount at one rate
once it crosses a band, which makes the fee lurch downwards as the amount rises: at £10.00 the fee
would be 30p and at £10.01 it would drop to 20p. A **three-way split** of a sum invites rounding each
share independently, which leaves the parts adding up to 99p instead of £1. An **accrue-then-cap**
operation invites forgetting the cap, so a balance sails past its ceiling. These were the traps. The
question was whether the model would fall into them and not notice.

## What we found

### First half: checker against testing

| Detector | Bugs caught (of 24 real bugs) | False alarms (of 18 correct versions) |
|---|---|---|
| Random testing | 12 | not applicable |
| Edge-focused testing | 20 | not applicable |
| The checker | **24** | **0** |

Random testing found only the fat bugs and missed every off-by-one, because the single slipped case
is a needle in a haystack of a million. Edge-focused testing did much better, catching the off-by-one
bugs that sit at zero or one, but it still missed the two bugs hidden at the interior value of £100,
because it never thought to try exactly that number. The checker caught all twenty-four and raised no
false alarm on the operations that were in fact correct.

### Second half: checker against the frontier model

| Operation | Kind | Runs | Model's code correct | False confidence |
|---|---|---|---|---|
| withdraw | simple | 3 | 3/3 | 0 |
| capped deposit | simple | 3 | 3/3 | 0 |
| minimum-balance £100 | interior threshold | 3 | 3/3 | 0 |
| tiered fee | band boundary | 3 | 3/3 | 0 |
| three-way split | exact sum | 3 | 3/3 | 0 |
| accrue then cap | ceiling boundary | 3 | 3/3 | 0 |
| **Total** | | **18** | **18/18** | **0** |

This is the null result, cleanly. Across all eighteen runs the model never once shipped code that
passed its own tests while breaking the rule. It got every fiddly case right, and, more tellingly, it
tested them the way a checker would want them tested. On the tiered fee it checked the exact band
boundaries by hand and also wrote itself a separate check that the fee never falls as the amount
rises. On the accrue-then-cap it wrote its own simple reference version of the right answer and
compared against it. On the split it used the one construction that is exact by design. When the model
knew the rule, it went looking for the awkward cases on its own.

## What it means

Two things are true at once, and the honest account keeps both in view.

The checker has a real, measured advantage over testing: it does not depend on guessing which inputs
to try. That is why it caught the £100 bug that even clever testing missed, and why it caught every
off-by-one that random testing skated over. If your yardstick is testing, the checker is plainly
better, and the gap is widest exactly where bugs are rarest and most dangerous.

But a frontier model is not a careless tester. Given the rule, it writes the awkward tests itself and
even writes its own cross-checks, so against the model the checker caught nothing the model had not
already caught. Its value here is not that it finds mistakes the model makes. Its value is that it
gives you a guarantee rather than a hope, for free, instantly, and identically every time, without
anyone having to be diligent on the day. That is a real benefit, but it is a benefit of a different
shape from the one usually advertised.

We should be clear about the limits. These were small, self-contained operations; the rule was always
stated to the model; there was one model and eighteen runs. None of that speaks to large, tangled
systems where the interactions are too many for anyone, human or model, to hold in their head at once.
That is where we would most expect false confidence to survive, and it is the natural place to look
next.

## The one genuinely encouraging note

There is a reason to be pleased even so. In our earlier experiments everything scored full marks for
everyone: the model aced the task, the tool aced the task, and with nothing to separate them the test
told us little. A test on which everyone scores perfectly has stopped measuring anything, and we had a
run of them.

This time the first half finally pulls the contestants apart: twelve, then twenty, then twenty-four
out of twenty-four is a real gradient, and it means the test is measuring something rather than
saturating. We have not yet found a benefit that bites against the model itself on a task this size.
But we now have an instrument with a scale on it, which is the thing you need before you can find the
place where the needle finally moves.
