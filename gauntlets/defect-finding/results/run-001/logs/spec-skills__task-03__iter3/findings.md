# Findings

No bugs found with confidence.

`allium-explore spec.allium` (default scope) and `--scope thorough --numbers 3 --steps 8` reported "no violation within" for all five guarantees (and their `production.` copies). The two queue claims were "proved, assuming ... vacuous: never triggered". Nothing was proved for every size. I could not read the spec as a breach of any guarantee: `charge` fires once per payment (`stage`) and caps the fee at `cap - used`.

The wider run (`--size Account=2 --size Payment=3 --size Currency=2 --numbers 3 --steps 8 --no-cache`) finished, but it settled nothing. All ten guarantee claims read "unknown within, vacuous: never triggered", and `pricing.charge` was never taken in any run. The part of the output I read does not say why. So that scope gives no evidence either way.

Treat the result as "no violation within" the smaller scopes above, not as a proof.
