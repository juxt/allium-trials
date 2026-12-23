# Findings

No bugs found that I am confident of.

Checked with `allium-explore` on `production` (tolerance 0), at the default scope and at `thorough` (3 Node, 2 Key, numbers up to 2, 14 steps):
- `one-holder-per-term`, `terms-never-go-back`, `grants.received-is-a-prefix-of-sent` and `deadlock-free`: no violation within scope. These are bounded searches, not proofs.
- `applies.received-is-a-prefix-of-sent`: proved, but vacuous (never triggered).

Caveats, none of them a demonstrated bug:
- `terms-never-go-back` holds only because `production` uses `tolerance := 0`. With a tolerance above 0, `Register` accepts a write from an earlier term after a later one, which breaks the guarantee. No such configuration is declared.
- Crashed components are never restarted in the model, so recovery behaviour is not exercised.
- Seven placeholders in the store library are not read by the checker.
