"""Concurrency experiment, formal arm. Fineract-grounded.

The operation is a savings withdrawal, faithful to Apache Fineract's SavingsAccount: it READS the
balance, CHECKS that the withdrawal keeps the balance at or above `minRequiredBalance` (Fineract's
InsufficientAccountBalanceException guard), then WRITES the new balance. Under concurrency the check
can be made on a stale read, so two withdrawals that would each be legal in isolation can both pass
and overdraw the account. This is the classic lost-update / TOCTOU race, and it is exactly the hazard
Fineract relies on the database's locking to prevent.

Atomic steps of withdrawal i on amount a_i, over a shared `balance`:
    read_i   : t_i := balance
    check_i  : pass_i := (t_i - a_i >= minreq)
    write_i  : if pass_i: balance := balance - a_i     (recompute from committed debits)

Invariant (from the spec, checked by the shipped `allium monitor`): balance >= minreq at every
committed state. The FORMAL ARM enumerates every interleaving of the concurrent withdrawals' atomic
steps (a thin bounded-interleaving driver -- the capability the CLI would need), runs the operation
semantics to produce a trace, and asks `allium monitor` whether any state breaches the invariant.
"""
import itertools, subprocess, os, json

ALLIUM = "/Users/hgarner/code/allium-tools/target/debug/allium"
SPEC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "savings.allium")


def run_interleaving(B0, minreq, amounts, order):
    """order: a list of (op_index, step) preserving per-op order read<check<write. Returns the list
    of committed balances (one per executed write) starting from B0, or raises on an illegal order."""
    balance = B0
    t = {}          # local read per op
    passed = {}     # check result per op
    committed = [B0]
    for (i, step) in order:
        if step == "read":
            t[i] = balance
        elif step == "check":
            passed[i] = (t[i] - amounts[i] >= minreq)
        elif step == "write":
            if passed.get(i):
                balance = balance - amounts[i]
                committed.append(balance)
    return committed


def all_interleavings(n):
    """every interleaving of n operations each with steps read<check<write, preserving per-op order."""
    steps = []
    for i in range(n):
        steps.append([(i, "read"), (i, "check"), (i, "write")])
    # merge n ordered sequences: choose at each point which op advances
    def merge(seqs):
        if all(not s for s in seqs):
            yield []
            return
        for i, s in enumerate(seqs):
            if s:
                head = s[0]
                rest = [x[:] for x in seqs]
                rest[i] = s[1:]
                for tail in merge(rest):
                    yield [head] + tail
    return merge([s[:] for s in steps])


def trace_to_file(committed, minreq, path):
    with open(path, "w") as f:
        for p, bal in enumerate(committed):
            f.write(f"period={p} balance={bal} minreq={minreq}\n")


def monitor_violates(committed, minreq):
    """Ask the shipped `allium monitor` whether this trace breaches the invariant."""
    tf = "/tmp/conc_trace.txt"
    trace_to_file(committed, minreq, tf)
    out = subprocess.run([ALLIUM, "monitor", SPEC, tf], capture_output=True, text=True, timeout=30)
    try:
        j = json.loads(out.stdout)
    except Exception:
        return None
    return j.get("ok") is False


def formal_arm(B0, minreq, amounts, use_monitor=True):
    """Exhaustive: does ANY interleaving breach the invariant? Returns (violation_exists, witness_order,
    n_interleavings, n_violating). Uses `allium monitor` for the per-trace check when use_monitor."""
    n = len(amounts)
    total = 0
    violating = 0
    witness = None
    for order in all_interleavings(n):
        total += 1
        committed = run_interleaving(B0, minreq, amounts, order)
        if use_monitor:
            bad = monitor_violates(committed, minreq)
        else:
            bad = any(b < minreq for b in committed)
        if bad:
            violating += 1
            if witness is None:
                witness = order
    return (witness is not None), witness, total, violating


if __name__ == "__main__":
    # sanity: the classic 2-withdrawal race must be found; a safe scenario must not.
    for name, (B0, M, amts) in {
        "classic 2x600 on 1000 (race)": (1000, 0, [600, 600]),
        "safe 2x300 on 1000 (no race)": (1000, 0, [300, 300]),
    }.items():
        # fast check first (no monitor), then confirm the witness via the shipped monitor
        ex, wit, tot, vio = formal_arm(B0, M, amts, use_monitor=False)
        confirmed = None
        if ex:
            committed = run_interleaving(B0, M, amts, wit)
            confirmed = monitor_violates(committed, M)
        print(f"{name}: violation_exists={ex}  interleavings={tot} violating={vio}  "
              f"monitor_confirms_witness={confirmed}")
        if ex:
            print(f"    witness order: {[f'{i}.{s}' for i,s in wit]}")
            print(f"    committed balances: {run_interleaving(B0,M,amts,wit)}")
