"""Tier-1b: the two 'config' misses are honest boundaries. wrong_rate leaves the schedule internally
consistent (interest = wrong_rate * balance still holds), so invariants over emitted fields alone
cannot catch it. FIX: pin the contract rate as an external `given expected_rate` and use a
rate-appropriate tolerance. Then a wrong-rate DEPLOYMENT is caught, with a localising witness."""
import subprocess, os, json
from decimal import Decimal
import engine as E
ALL="/Users/hgarner/code/allium-tools/target/debug/allium"
HERE=os.path.dirname(os.path.abspath(__file__))
SPEC=os.path.join(HERE,"loan_extref.allium")
def mon(trace,tol):
    open("/tmp/ms_b.txt","w").write(trace)
    return json.loads(subprocess.run([ALL,"monitor",SPEC,"/tmp/ms_b.txt","--tol",tol],capture_output=True,text=True).stdout)
caught=0; tot=0
for p in [12000,120000,500000]:
    for rt in [3.0,6.0,9.9]:
        for t in [12,24]:
            tot+=1
            correct=Decimal(rt)/Decimal(100)/Decimal(12)
            wrong=correct+Decimal("0.0005")
            sch=E.compute_schedule(p,rt,t,cfg={"rate_factor_override":wrong})
            trace=f"given expected_rate={correct}\n"+E.project(sch)
            j=mon(trace,"0.0000001")
            if j["ok"] is False: caught+=1
print(f"wrong-rate deployment, rate pinned as external given: caught {caught}/{tot}")
