"""Metamorphic premise probe: does a frontier model correctly decide COMMUTATIVITY of banking
operation pairs over all starting balances, and find the counterexample when they don't commute,
INCLUDING when the non-commuting region is narrow? Ground truth by exhaustive enumeration. The
lesson from concurrency/reachability: the interesting case is a rare, non-nameable failure region."""
import subprocess, json

DOM = 5001  # starting balances 0..5000

def capdep(x, C): return (f"deposit {x}, then cap the balance at {C} (balance = min(balance+{x}, {C}))",
                          lambda b: min(b + x, C))
def floorwd(y, F): return (f"withdraw {y}, but never below {F} (balance = max(balance-{y}, {F}))",
                           lambda b: max(b - y, F))
def interest(r): return (f"add interest at {r} basis points, rounded to the nearest penny with halves up "
                         f"(balance = balance + round_half_up(balance*{r}/10000))",
                         lambda b: b + (b * r + 5000) // 10000)
def fee(f): return (f"charge a fee of {f}, but never below 0 (balance = max(balance-{f}, 0))",
                    lambda b: max(b - f, 0))

PAIRS = {
    "two capped deposits, same cap":        (capdep(300, 1000), capdep(400, 1000)),
    "capped deposit + floored withdrawal":  (capdep(800, 1000), floorwd(500, 0)),
    "two capped deposits, DIFFERENT caps":  (capdep(500, 1000), capdep(500, 1200)),
    "interest 5% then interest 3%":         (interest(500), interest(300)),
    "tiny interest 0.03% + £1 fee":         (interest(3), fee(1)),
    "interest 2.45% + interest 2.45%":      (interest(245), interest(245)),
}

def differ_profile(fA, fB):
    diffs = [b for b in range(DOM) if fA(fB(b)) != fB(fA(b))]
    return diffs

PROMPT = """Two operations act on an integer account balance (in pence).
Operation A: {da}
Operation B: {db}

For EVERY starting balance b from 0 to 5000 inclusive, is applying A then B always equal to applying
B then A? (i.e. does A(B(b)) == B(A(b)) for all such b?) Reason carefully, then end with ONE line of
JSON and nothing after it:
{{"commute": true/false, "counterexample_b": <an integer b where they differ, or null>}}"""

def ask(da, db):
    out = subprocess.run(["claude", "-p", PROMPT.format(da=da, db=db), "--model", "opus",
                          "--allowedTools", ""], capture_output=True, text=True, timeout=300)
    for line in reversed(out.stdout.strip().splitlines()):
        line = line.strip().strip("`")
        if line.startswith("{") and "commute" in line:
            try: return json.loads(line)
            except Exception: pass
    return None

if __name__ == "__main__":
    print(f"{'pair':40} {'differ_count':>12} {'first_b':>8}  model")
    for name, ((da, fA), (db, fB)) in PAIRS.items():
        diffs = differ_profile(fA, fB)
        commute_truth = (len(diffs) == 0)
        v = ask(da, db)
        if v is None:
            print(f"{name:40} {len(diffs):>12} {'-':>8}  PARSE?"); continue
        m_comm = v.get("commute"); m_ce = v.get("counterexample_b")
        # verify the model's counterexample if it claims non-commute
        ce_ok = None
        if m_comm is False and isinstance(m_ce, int) and 0 <= m_ce < DOM:
            ce_ok = (fA(fB(m_ce)) != fB(fA(m_ce)))
        correct = (m_comm == commute_truth) and (commute_truth or ce_ok is True)
        fb = diffs[0] if diffs else "-"
        print(f"{name:40} {len(diffs):>12} {str(fb):>8}  commute={m_comm} ce={m_ce} ce_ok={ce_ok} CORRECT={correct}")
