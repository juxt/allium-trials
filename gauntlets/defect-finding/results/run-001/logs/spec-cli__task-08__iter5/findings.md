# Findings

No bugs found that I am confident of.

## What I ran
`allium-explore spec.allium --libraries libraries`, at three scopes:
- the default scope;
- `--size 2 --numbers 2 --steps 12`;
- `--size Node=2 --size Key=1 --size Value=1 --numbers 3 --steps 14`.

At all three, `one-holder-per-term`, `terms-never-go-back`, `grants.received-is-a-prefix-of-sent` and `deadlock-free` came back "no violation within" the scope.
`applies.received-is-a-prefix-of-sent` was proved, but vacuously, because nothing in the scope triggered it.
`--scope thorough` returned "unknown within" for the four searched claims. The search did not finish there, so that scope gives no verdict either way.

## Reasoning
- Terms are unique. The term lives in `terms`, a TransactionalStore. The coordinator has no restart path, so the term counter is never reset.
- The `cache` Memory store can restart on its own and reset `holder` to none. That only makes `hand-over` issue a fresh, higher term, so it doesn't break uniqueness.
- Writes never go back in term. With `tolerance := 0`, the register refuses any write whose term is below `highest`.
- `highest` lives in a transactional store, so it survives a register crash.

## Caveats
- The only instantiated configuration is `production`, with `tolerance := 0`. A non-zero `tolerance` would let the register apply an earlier-term write and break `terms-never-go-back`. The spec never instantiates one, so I don't count that as a bug.
- Crash recovery is outside every verdict, because nothing wires a restart for the crashed components.
- The checker lists seven guarantees as "not yet expressible", and no verdict covers them.
- These are bounded verdicts, not proofs.
