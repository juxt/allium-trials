# Findings

No bugs found.

Checked with `allium-explore` in these scopes: the derived default, `fast`, `thorough`, and `--size 2 --numbers 3 --steps 8`. In every one, all five `Charging` guarantees, for both `Pricing` and `Bank`, came back "no violation within" the scope. The guarantees are one fee per payment, fees within the cap, domestic fee ceiling, foreign fee ceiling, and debit equals cost plus fee. None is proved for every size, because the proof search left the per-action obligations open.

I also read the `charge` action by hand:
- `stage` stops a payment being charged twice.
- The fee is clamped to `cap - used`.
- `used` grows by exactly the fee sent.
- The debit is `cost + fee`.

`--reads-after-writes` flags that `used`, the debit and the fee event read `fee(p)` after it is written in the same step. The tool's runs treat those reads as seeing the new value, so I did not count this as a bug.

The two queue prefix claims are vacuous: no run triggers them.
