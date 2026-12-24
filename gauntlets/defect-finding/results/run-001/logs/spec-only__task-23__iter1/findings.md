# Findings

## 1. `terms-never-go-back` broken: the register keeps its high-water mark in `Memory`, which can reset while the register runs

**Guarantee broken:** `Leadership.terms-never-go-back`. Once a write of some term is applied, no write of an earlier term is applied after it.

**Cause:** In `Cluster`, `cache = Memory |> fails-with(world.register-machine)`, and `Register` keeps `highest` in `cache`. The `Memory` component in `store.allium` has an `action process-restarts`. It is enabled at any time, and it sets every slot back to `none`, so `highest` goes back to its start value of 0. Only `SteadyMemory` asserts `never(m.process-restarts)`, and `Cluster` doesn't use it. The register itself keeps running, because this is a process restart and not a crash of the machine. The fence check `t + tolerance >= highest` then compares against 0 and accepts any term. The durable `fence` store holds only `value(k)`. The high-water mark isn't in it.

**Run** (`production`, tolerance 0, no loss and no machine crash needed):
1. The coordinator runs `hand-over(A)`. It sends `granted(A, 1)`, and node A gets `lease(A) = some(1)`.
2. The coordinator runs `hand-over(B)`. It sends `granted(B, 2)`, and node B gets `lease(B) = some(2)`. Node A is not told and still holds lease 1.
3. Node B runs `write(B, k, 2, v)`. The register checks `2 >= 0`, sets `highest := 2`, and sends `applied(B, k, 2, v)`.
4. `cache.process-restarts` fires, so `highest` is 0 again.
5. Node A runs `write(A, k, 1, v')`. Its lease is still 1 and `written(A, k)` is none. The register checks `1 + 0 >= 0`, which is true. It applies the write and sends `applied(A, k, 1, v')`.

`applies.sent` is now `[applied(B,k,2,v), applied(A,k,1,v')]`. The second entry has a term lower than the first, which violates the guarantee. The deposed node's write overwrites the newer leader's value.

**Fix:** Keep `highest` in the durable `fence` store, or use a memory that can't reset, and make sure the register recovers its high-water mark. A machine crash also clears `Memory` through `on crash`, so the same hole would open if the register were ever made recoverable.

## Checked, no bug found
- `one-holder-per-term`: `term` and `holder` live in the transactional `terms` store. The store survives a crash, and `term` only increases, so no term is granted twice.
