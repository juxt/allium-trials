"""A running transfer system, faithful to XFRFUN.cbl's money-movement logic, under REAL concurrent
load against a REAL PostgreSQL database. The per-transfer logic mirrors XFRFUN exactly:
  - two balance columns per account (avail, actual), both moved by the amount (XFRFUN moves both);
  - a transfer debits FROM (both columns - amt) and credits TO (both columns + amt);
  - the two rows are touched lower-account-number-first (XFRFUN's IF COMM-FACCNO < COMM-TACCNO).
The ONLY thing that varies between runs is a deployment setting far from this logic: whether the
row-lock / ordering discipline is in force. Then we monitor the live ledger with the distilled spec's
CONSERVATION invariant. This is a faithful reproduction of the transfer logic, not the CICS/DB2 binary
(which needs z/OS); the logic, the two columns, and the lock ordering are taken from the real code.
"""
import threading, pg8000, sys, random

DSN = dict(host="localhost", port=55432, database="bank", user="postgres", password="pw")
def conn(): return pg8000.connect(**DSN)

N_ACCOUNTS = 8
START = 1000        # each account starts with 1000 in both columns

def setup():
    c = conn(); cur = c.cursor()
    cur.execute("DROP TABLE IF EXISTS acct; DROP TABLE IF EXISTS xlog;")
    cur.execute("CREATE TABLE acct (id int primary key, avail numeric(14,2), actual numeric(14,2));")
    cur.execute("CREATE TABLE xlog (seq serial primary key, total_avail numeric(14,2), total_actual numeric(14,2));")
    for i in range(N_ACCOUNTS):
        cur.execute("INSERT INTO acct VALUES (%s,%s,%s)", (i, START, START))
    c.commit(); c.close()

def transfer(c, frm, to, amt, guarded):
    """XFRFUN-faithful transfer: touch the two accounts lower-number-first; debit FROM, credit TO,
    both columns. guarded => SELECT ... FOR UPDATE in order (XFRFUN's lock discipline); unguarded =>
    plain reads (the misconfiguration: no row lock)."""
    cur = c.cursor()
    cur.execute("BEGIN")
    lock = " FOR UPDATE" if guarded else ""
    lo, hi = (frm, to) if frm < to else (to, frm)     # lower account number first (XFRFUN)
    cur.execute(f"SELECT id, avail, actual FROM acct WHERE id=%s{lock}", (lo,))
    r_lo = cur.fetchone()
    cur.execute(f"SELECT id, avail, actual FROM acct WHERE id=%s{lock}", (hi,))
    r_hi = cur.fetchone()
    bal = {r_lo[0]: [float(r_lo[1]), float(r_lo[2])], r_hi[0]: [float(r_hi[1]), float(r_hi[2])]}
    # debit FROM both columns, credit TO both columns (XFRFUN: no overdraft check)
    bal[frm][0] -= amt; bal[frm][1] -= amt
    bal[to][0]  += amt; bal[to][1]  += amt
    for aid in (lo, hi):
        cur.execute("UPDATE acct SET avail=%s, actual=%s WHERE id=%s", (bal[aid][0], bal[aid][1], aid))
    # record the committed system total (what a live monitor would observe)
    cur.execute("SELECT sum(avail), sum(actual) FROM acct")
    ta, tc = cur.fetchone()
    cur.execute("INSERT INTO xlog (total_avail, total_actual) VALUES (%s,%s)", (ta, tc))
    c.commit()

def worker(pairs, amt, guarded, seed):
    c = conn(); rng = random.Random(seed)
    for (frm, to) in pairs:
        for attempt in range(50):
            try:
                transfer(c, frm, to, amt, guarded); break
            except Exception:
                c.rollback()
    c.close()

def run(guarded, n_workers=12, per_worker=15, amt=10, seed0=1):
    setup()
    threads = []
    for w in range(n_workers):
        rng = random.Random(seed0 + w)
        # each worker does transfers between random distinct accounts (contending on shared accounts)
        pairs = [tuple(rng.sample(range(N_ACCOUNTS), 2)) for _ in range(per_worker)]
        threads.append(threading.Thread(target=worker, args=(pairs, amt, guarded, seed0 + w)))
    for t in threads: t.start()
    for t in threads: t.join()
    c = conn(); cur = c.cursor()
    cur.execute("SELECT total_avail FROM xlog ORDER BY seq")
    states = [float(r[0]) for r in cur.fetchall()]
    cur.execute("SELECT sum(avail) FROM acct"); final = float(cur.fetchone()[0])
    c.close()
    return dict(guarded=guarded, initial_total=START * N_ACCOUNTS, final_total=final, states=states,
               n=len(states))

def write_trace(res, path):
    """The live ledger as a monitor trace: the observed system total after each committed transfer,
    against the constant it must equal (conservation)."""
    with open(path, "w") as f:
        for i, tot in enumerate(res["states"]):
            f.write(f"period={i} total={tot} conserved_total={res['initial_total']}\n")

if __name__ == "__main__":
    g = sys.argv[1] == "guarded" if len(sys.argv) > 1 else True
    r = run(guarded=g)
    print(f"{r['guarded']} initial={r['initial_total']} final={r['final_total']} "
          f"lost={round(r['final_total']-r['initial_total'],2)} transfers={r['n']}")
