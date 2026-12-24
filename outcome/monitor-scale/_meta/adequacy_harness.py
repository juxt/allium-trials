"""Spec-adequacy test: does a monitoring spec actually catch a WRONG VALUE, or only inconsistency?

This mechanises step 4 of the distill skill (the completeness/mutation check) so it is enforced, not
remembered. We generate loan schedules that are INTERNALLY CONSISTENT but computed with the WRONG rate
(a value error that keeps every relational identity satisfied), and ask each spec whether it catches
them. A relational-only spec is expected to be blind; a spec with one absolute value invariant pinned
to the contract rate is expected to catch every one. If a spec scores 0 here it has the blind spot the
13-identity real-Fineract suite had.
"""
import subprocess, json, os
from decimal import Decimal
import engine as E

ALL = "/Users/hgarner/code/allium-tools/target/debug/allium"
HERE = os.path.dirname(os.path.abspath(__file__))

REL = os.path.join(HERE, "adq_relational.allium")
ABS = os.path.join(HERE, "adq_with_law.allium")

open(REL, "w").write("""-- allium: 4
-- RELATIONAL-ONLY suite: relations between outputs. Blind to self-consistent value errors.
component LoanSchedule
  entity Period
  given disbursed : Money
  observable state emi(Period) : Money
  observable state interest(Period) : Money
  observable state principal(Period) : Money
  observable state outstanding_start(Period) : Money
  observable state outstanding_end(Period) : Money
  invariant principal_split means every p :: principal(p) = emi(p) - interest(p)
  invariant balance_roll means every p :: outstanding_end(p) = outstanding_start(p) - principal(p)
  invariant interest_nonneg means every p :: interest(p) >= 0
  invariant interest_le_emi means every p :: interest(p) <= emi(p)
  invariant conservation means sum p :: principal(p) = disbursed
end
""")

open(ABS, "w").write("""-- allium: 4
-- RELATIONAL + one ABSOLUTE value invariant pinned to the contract rate (an external given).
component LoanSchedule
  entity Period
  given disbursed : Money
  given contract_monthly : Rate
  observable state emi(Period) : Money
  observable state interest(Period) : Money
  observable state principal(Period) : Money
  observable state outstanding_start(Period) : Money
  observable state outstanding_end(Period) : Money
  invariant principal_split means every p :: principal(p) = emi(p) - interest(p)
  invariant balance_roll means every p :: outstanding_end(p) = outstanding_start(p) - principal(p)
  invariant conservation means sum p :: principal(p) = disbursed
  invariant interest_law means every p :: interest(p) = contract_monthly * outstanding_start(p)
end
""")


def monitor(spec, trace, tol="0.02"):
    open("/tmp/adq.txt", "w").write(trace)
    d = json.loads(subprocess.run([ALL, "monitor", spec, "/tmp/adq.txt", "--tol", tol],
                                  capture_output=True, text=True).stdout)
    return d.get("ok"), d.get("monitored")


def trace_for(principal, annual, cfg=None, contract_monthly=None):
    sch = E.compute_schedule(principal, annual, 12, cfg=cfg)
    body = E.project(sch)
    if contract_monthly is not None:
        body = f"given contract_monthly={contract_monthly}\n" + body
    return body


def main():
    loans = [(120000, 6.0), (50000, 9.9), (250000, 3.0), (12000, 15.0)]
    print("=== SANITY: correct schedule must PASS both specs ===")
    for p, a in loans:
        cm = Decimal(a) / Decimal(100) / Decimal(12)
        rel_ok, _ = monitor(REL, trace_for(p, a))
        abs_ok, mon = monitor(ABS, trace_for(p, a, contract_monthly=cm))
        print(f"  P={p} r={a}%: relational={rel_ok}  with_law={abs_ok} ({mon} monitored)")

    print("\n=== MUTATION: schedule computed with the WRONG rate (value wrong, structure consistent) ===")
    print(f"{'loan':18} {'wrong rate':>10} {'relational':>12} {'with_law':>10}")
    rel_caught = abs_caught = total = 0
    for p, a in loans:
        cm = Decimal(a) / Decimal(100) / Decimal(12)             # contract rate
        for delta in [0.5, 1.0, 2.0]:                            # rate is off by delta percentage pts
            wrong_annual = a + delta
            override = Decimal(wrong_annual) / Decimal(100) / Decimal(12)
            cfg = {"rate_factor_override": override}
            total += 1
            rel_ok, _ = monitor(REL, trace_for(p, a, cfg=cfg))
            abs_ok, _ = monitor(ABS, trace_for(p, a, cfg=cfg, contract_monthly=cm))
            # "caught" = monitor reports NOT ok
            if rel_ok is False: rel_caught += 1
            if abs_ok is False: abs_caught += 1
            print(f"  P={p:<6} r={a:<4}    {wrong_annual:>10} {('CAUGHT' if rel_ok is False else 'missed'):>12} "
                  f"{('CAUGHT' if abs_ok is False else 'missed'):>10}")
    print(f"\nADEQUACY on {total} self-consistent wrong-value mutants:")
    print(f"  relational-only spec: caught {rel_caught}/{total}   <- blind spot if 0")
    print(f"  spec + absolute law : caught {abs_caught}/{total}")
    # the test assertion
    ok = (rel_caught == 0 and abs_caught == total)
    print(f"\nRESULT: {'as expected — relational blind, absolute adequate' if ok else 'UNEXPECTED, investigate'}")
    return ok


if __name__ == "__main__":
    main()
