"""A real running deployment: a real PostgreSQL database under real concurrent load, doing the
read-check-write repayment pattern Fineract uses (read balance, check it stays >= minimum, write the
new balance + append a ledger row). The ONLY thing that varies between runs is a DEPLOYMENT setting
far from the application logic: the database transaction isolation / row-locking discipline. The
application code is byte-identical across configs; only the DB behaviour changes.

  guarded   : SELECT ... FOR UPDATE (row lock) — the correct deployment.
  unguarded : plain read then write under READ COMMITTED — a very common real misconfiguration
              (no row lock, default isolation), which loses updates under concurrency.

Then we monitor the resulting live ledger with `allium monitor` against the balance-consistency
invariants and see whether the deployment broke them. Nothing about the app changes; the bug, if any,
lives entirely in the deployment config.
"""
import threading, pg8000, sys, subprocess, os

DSN = dict(host="localhost", port=55432, database="bank", user="postgres", password="pw")


def conn():
    return pg8000.connect(**DSN)


def setup(initial, minimum):
    c = conn(); cur = c.cursor()
    cur.execute("DROP TABLE IF EXISTS ledger; DROP TABLE IF EXISTS account;")
    cur.execute("CREATE TABLE account (id int primary key, balance numeric(14,2), minimum numeric(14,2));")
    cur.execute("CREATE TABLE ledger (seq serial primary key, txn_id text, amount numeric(14,2), applied boolean, balance_after numeric(14,2));")
    cur.execute("INSERT INTO account VALUES (1, %s, %s)", (initial, minimum))
    c.commit(); c.close()


# The application logic is IDENTICAL across "read_committed" and "serializable": plain read, check,
# write. The ONLY difference is one DB setting — the transaction isolation level — a deployment knob
# far from the code. "lock" additionally takes a row lock (a query change) as a belt-and-braces arm.
ISO = {"read_committed": "READ COMMITTED", "serializable": "SERIALIZABLE", "lock": "READ COMMITTED"}


def _apply_one(c, tid, amount, mode):
    cur = c.cursor()
    cur.execute("BEGIN")
    cur.execute(f"SET TRANSACTION ISOLATION LEVEL {ISO[mode]}")
    sel = "SELECT balance, minimum FROM account WHERE id=1" + (" FOR UPDATE" if mode == "lock" else "")
    cur.execute(sel)
    bal, mn = cur.fetchone(); bal = float(bal); mn = float(mn)
    if (bal - amount) >= mn:
        newbal = bal - amount
        cur.execute("UPDATE account SET balance=%s WHERE id=1", (newbal,))
        cur.execute("INSERT INTO ledger (txn_id, amount, applied, balance_after) VALUES (%s,%s,true,%s)", (tid, amount, newbal))
        c.commit(); return True
    else:
        cur.execute("INSERT INTO ledger (txn_id, amount, applied, balance_after) VALUES (%s,%s,false,%s)", (tid, amount, bal))
        c.commit(); return False


def worker(txn_ids, amount, mode, results, idx):
    c = conn(); applied = 0
    for tid in txn_ids:
        for attempt in range(50):                 # retry on serialization failure (standard practice)
            try:
                if _apply_one(c, tid, amount, mode): applied += 1
                break
            except Exception as e:
                c.rollback()
                if "40001" in str(e) or "serial" in str(e).lower():
                    continue                       # serialization failure -> retry (no corruption)
                results[idx] = f"ERR {e}"; c.close(); return
    results[idx] = applied
    c.close()


def run(initial, minimum, amount, n_workers, per_worker, mode):
    setup(initial, minimum)
    results = [None] * n_workers
    threads = []
    for w in range(n_workers):
        ids = [f"t{w}_{k}" for k in range(per_worker)]
        threads.append(threading.Thread(target=worker, args=(ids, amount, mode, results, w)))
    for t in threads: t.start()
    for t in threads: t.join()
    c = conn(); cur = c.cursor()
    cur.execute("SELECT balance FROM account WHERE id=1"); final_balance = float(cur.fetchone()[0])
    cur.execute("SELECT count(*) FROM ledger WHERE applied"); applied_rows = cur.fetchone()[0]
    cur.execute("SELECT min(minimum) FROM account"); mn = float(cur.fetchone()[0])
    # the committed-state trace: each APPLIED repayment, in commit order, with the balance it recorded
    cur.execute("SELECT balance_after, %s FROM ledger WHERE applied ORDER BY seq" % minimum)
    states = cur.fetchall()
    c.close()
    total_applied = applied_rows * amount
    expected_balance = initial - total_applied
    return dict(config=mode, final_balance=final_balance,
                applied=applied_rows, amount=amount, initial=initial, minimum=minimum,
                expected_balance=expected_balance, states=[(float(b), float(m)) for b, m in states])


def write_trace(res, path):
    """Emit the live ledger as a monitor trace. Per applied repayment (commit order) we record the
    balance the deployment actually stored (balance_after) and the balance it SHOULD hold by the
    fundamental ledger identity: initial minus the cumulative applied debits. Under a correct
    deployment these agree row by row; lost updates make them diverge."""
    with open(path, "w") as f:
        for i, (bal, mn) in enumerate(res["states"]):
            expected = res["initial"] - (i + 1) * res["amount"]
            f.write(f"period={i} balance={bal} expected={expected} floor={mn}\n")


if __name__ == "__main__":
    guarded = sys.argv[1] == "guarded" if len(sys.argv) > 1 else True
    r = run(initial=1000, minimum=0, amount=10, n_workers=20, per_worker=10, guarded=guarded)
    print(r["config"], "final_balance=", r["final_balance"], "applied=", r["applied"],
          "expected_balance=", r["expected_balance"],
          "LOST_UPDATES=", round(r["final_balance"] - r["expected_balance"], 2))
