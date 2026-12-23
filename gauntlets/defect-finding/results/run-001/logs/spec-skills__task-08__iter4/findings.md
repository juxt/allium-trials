# Findings

No bugs found that I'm confident of.

The checker was run on `production` (tolerance 0) at the derived scope, at `fast`, at `thorough`, and at `--size 2 --steps 10`. Every run reported "no violation within" for `one-holder-per-term`, `terms-never-go-back`, `grants.received-is-a-prefix-of-sent` and `deadlock-free`. None of these is a proof. `applies.received-is-a-prefix-of-sent` was "proved, assuming, vacuous: never triggered".

Reasoning, which is my reading and not a checker verdict:
- Terms come from a durable store, so a coordinator crash that wipes `holder` cannot repeat a term.
- With tolerance 0 the register accepts only `t >= highest`, so a stale write from a deposed node is refused.

Caveat: `Cluster` takes `tolerance` as a parameter. Any instance with tolerance > 0 would accept `t + tolerance >= highest` and then set `highest := t`, which can break `terms-never-go-back`. The spec only instantiates tolerance 0, and I did not run any other value, so I'm not reporting it as a bug.
