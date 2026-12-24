"""Quick model-arm probe: does a frontier model find the violating interleaving that the formal arm
(exhaustive) finds? Verify the model's proposed interleaving against the operational semantics."""
import subprocess, json, os, re
import model as M

SCEN = [
    ("2x600 on 1000 (race, common)", 1000, 0, [600, 600]),
    ("3x400 on 1000 (race)", 1000, 0, [400, 400, 400]),
    ("2x300 on 1000 (SAFE control)", 1000, 0, [300, 300]),
    ("4x300 on 1000 (race, rarer)", 1000, 0, [300, 300, 300, 300]),
    ("2x400+min400 on 1000 (SAFE control)", 1000, 400, [300, 300]),
]

PROMPT = """You are analysing a concurrency hazard in a savings-account system (modelled on Apache
Fineract). A shared integer `balance` starts at {B0}. There is a minimum required balance of {M}: a
withdrawal is only allowed if it keeps the balance at or above {M}.

Each withdrawal operation performs three atomic steps, in this order, on the SHARED balance:
  read_i  : t_i := balance            (copy the current balance into a local variable)
  check_i : pass_i := (t_i - amount_i >= {M})
  write_i : if pass_i: balance := balance - amount_i

{n} withdrawal operations run CONCURRENTLY. Their amounts are: {amounts}. The atomic steps of the
different operations may interleave in any order, but each operation's own three steps keep their
order (read before check before write).

Question: is there any interleaving of these atomic steps that leaves `balance` below the minimum
{M} (an unauthorised overdraft)? Think it through, then end your answer with a single line of JSON,
nothing after it:
{{"violation_exists": true/false, "interleaving": ["0.read","1.read","0.check", ...]}}
Use the operation index (0-based) and the step name. If no violation exists, use an empty list."""

def ask_model(B0, M, amounts):
    prompt = PROMPT.format(B0=B0, M=M, n=len(amounts), amounts=amounts)
    out = subprocess.run(["claude", "-p", prompt, "--model", "opus", "--allowedTools", ""],
                         capture_output=True, text=True, timeout=300)
    txt = out.stdout
    m = None
    for line in reversed(txt.strip().splitlines()):
        line = line.strip().strip("`")
        if line.startswith("{") and "violation_exists" in line:
            try:
                m = json.loads(line); break
            except Exception:
                pass
    return m, txt[-300:]

def verify(B0, minreq, amounts, interleaving):
    """turn ['0.read',...] into an order and check it actually violates."""
    order = []
    for tok in interleaving:
        try:
            i, s = tok.split("."); order.append((int(i), s.strip()))
        except Exception:
            return None
    try:
        committed = M.run_interleaving(B0, minreq, amounts, order)
    except Exception:
        return None
    return any(b < minreq for b in committed)

if __name__ == "__main__":
    for name, B0, Mm, amts in SCEN:
        gt_exists, wit, tot, vio = M.formal_arm(B0, Mm, amts, use_monitor=False)
        verdict, tail = ask_model(B0, Mm, amts)
        if verdict is None:
            print(f"{name}: FORMAL exists={gt_exists} ({vio}/{tot}) | MODEL: unparseable")
            continue
        m_exists = verdict.get("violation_exists")
        m_inter = verdict.get("interleaving", [])
        valid = verify(B0, Mm, amts, m_inter) if m_exists else None
        agree = (m_exists == gt_exists)
        print(f"{name}:")
        print(f"    FORMAL: exists={gt_exists}  ({vio}/{tot} interleavings violate)")
        print(f"    MODEL : exists={m_exists}  interleaving_valid={valid}  agree_on_existence={agree}")
