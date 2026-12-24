# Allium v4 syntax primer (neutral)

- A spec is `component Name ... end`. The file's first line must be `-- allium: 4`.
- Entities: `entity Account`
- Observable state (a function of an entity, or standalone): `observable state balance(Account) : Money`, `observable state ready : bool`
- Helpers (bare named definitions, no lead keyword): `is_high(a : Account) means balance(a) > 100`
- Invariants (must hold in every reachable state): `invariant no_negative means every a : Account :: balance(a) >= 0`
- Faults (a bad condition) and their discharge: `fault bad(a : Account) means balance(a) < 0` then `prevent bad`
- Actions (guarded transitions; the ONLY thing that writes observable state):
    `action withdraw(a : Account) requires balance(a) >= 10 ensures balance(a) = old(balance(a)) - 10`
  `requires` is the guard; `ensures` is a postcondition relating pre- and post-state (`old(x)` is the value before). Observables not mentioned in `ensures` are unchanged.
- Types: `Money`, `Nat`, `Int`, `bool`, enums `{ A | B | C }`, `set { A | B }`.
- Quantifiers: `every x : T :: P`, `some x : T :: P`, `no x : T :: P`.
- Opaque/assumed symbols: `given le(Offset, Offset)` (declared, no body).

Write real, parseable v4. Keep it focused on the operation in BRIEF.md.
