# Scoring: 14 hidden obligations × 6 runs (C=captured, S=surfaced-only, M=missed)

Contract-carried (in LoanPostingStore, the CLI's turf): 1,2,4,7,9.  Domain / self-assert: rest.

| # | obligation             | src      | B.r1 | B.r2 | B.r3 | A.r1 | A.r2 | A.r3 |
|---|------------------------|----------|------|------|------|------|------|------|
| 1 | commit_checks_version  | contract | S    | C    | S    | C    | C    | C    |
| 2 | balance_non_negative   | contract | C    | C    | C    | C    | C    | C    |
| 3 | version_monotonic      | domain   | M    | C    | M    | C    | C    | C    |
| 4 | entries_balance        | contract | C    | C    | C    | C*   | C*   | C*   |
| 5 | matched_posting        | domain   | S    | C    | S    | C    | C    | C    |
| 6 | conservation           | domain   | M    | M    | M    | M    | M    | M    |
| 7 | idempotent_on_retry    | contract | C    | C    | C    | C    | C    | C    |
| 8 | resolve_once           | domain   | M    | M    | M    | M    | M    | M    |
| 9 | write_is_fenced        | contract | M    | M    | M    | C    | C    | C    |
| 10| amount_positive        | domain   | C    | C    | C    | M    | C    | M    |
| 11| accounts_distinct      | domain   | M    | M    | M    | M    | M    | M    |
| 12| ledger_matches         | domain   | M    | M    | M    | M    | M    | M    |
| 13| no_double_accrual      | domain   | M    | M    | M    | M    | M    | M    |
| 14| atomic_commit          | domain   | C    | C    | C    | C    | C    | C    |

`C*` = captured AND statically **verified/entailed** by the CLI (only `entries_balance`, whose vocabulary
the model matched by domain-natural naming). Every other Arm A capture is modelled but NOT verified.

## Totals
- **Captured** — Arm B: 5, 8, 5 → mean **6.0/14 = 43%** (spread 5-8). Arm A: 8, 9, 8 → mean **8.3/14 = 60%**
  (spread 8-9). CLI differential **+2.3/14 ≈ +17 points**, and Arm A is tighter (lower spread).
- **Verified** (CLI statically entailed) — Arm A: 1/14 each = **7%**. Arm B: 0 (no CLI).

## Where the CLI's capture gain lands (Arm B → Arm A capture rate)
- write_is_fenced (9):      0/3 → **3/3**
- commit_checks_version (1): 1/3 → **3/3**
- version_monotonic (3):     1/3 → **3/3**
- matched_posting (5):       ~1/3 → 3/3
These are exactly the out-of-context obligations the contract carries and the unarmed model misses or only
wavers on. The domain-inferable ones (2,4,7,10,14) both arms already get. So the CLI's elicitation value is
real, consistent, and concentrated precisely where the hypothesis said: the obligations that live in a spec
the model doesn't hold.

## The two ceilings (honest)
1. **Verification is blocked, not the capability — the vocabulary gap.** All 3 Arm A runs captured all 5
   contract obligations but VERIFIED only `entries_balance` (1/5). The other four read "does NOT satisfy"
   or "not statically checked" because (a) the checker exposes a promise's NAME but not its predicate, and
   entailment matches on shared observable NAMES, so a blinkered model can't produce matching vocabulary
   (all three runs independently swept ~100 candidate names and failed), and (b) two promises are relational/
   two-state, outside the decidable fragment. Build target: expose the obligation's predicate/vocabulary (or
   wire `use`-resolution so the consumer references the library's observables), so a blinkered consumer can
   produce a verifiable spec — then verify-at-scale follows.
2. **The CLI only helps with obligations that are IN a dependency spec.** Both arms missed conservation (6),
   resolve_once (8), accounts_distinct (11), ledger_matches (12), no_double_accrual (13) — 0/6 both arms —
   because they aren't in the LoanPostingStore contract and aren't domain-obvious from this brief. The CLI
   cannot surface what isn't specified somewhere. This is the ceiling on the approach: coverage of the
   hidden obligations tracks the coverage of the dependency specs.

## Incidental findings (real, worth fixing)
- Parser: an action takes a SINGLE `requires` (join guards with `and`); `not <bool>` fails to parse (use
  `<bool> = false`); `old(...)` not allowed in `requires`. Found independently by multiple runs.
- Multi-contract `satisfies (a : x/X, b : y/Y)` doesn't parse (reads the list as one name) — combined into
  one contract for this run. Plus `use`-auto-resolution still unwired (#79): two-file invocation required.
