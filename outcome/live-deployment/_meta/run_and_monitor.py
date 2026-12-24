import sys, subprocess, json
sys.path.insert(0, ".")
import deployment as D
ALL="/Users/hgarner/code/allium-tools/target/debug/allium"
SPEC="/Users/hgarner/code/allium-trials/outcome/live-deployment/_meta/ledger.allium"
MODES=["read_committed","serializable","lock"]
LABEL={"read_committed":"READ COMMITTED (default isolation, no lock)",
       "serializable":"SERIALIZABLE (isolation level only, same code+queries)",
       "lock":"READ COMMITTED + SELECT FOR UPDATE (row lock)"}
TRIALS=3
for mode in MODES:
    print(f"\n### {LABEL[mode]} ###")
    for t in range(TRIALS):
        r=D.run(initial=1000, minimum=0, amount=10, n_workers=20, per_worker=10, mode=mode)
        tf=f"/tmp/ledger_{mode}_{t}.trace"; D.write_trace(r, tf)
        d=json.loads(subprocess.run([ALL,"monitor",SPEC,tf,"--tol","0.005"],capture_output=True,text=True).stdout)
        lost=round(r['final_balance']-r['expected_balance'],2)
        badinv=[x['invariant'] for x in d.get("results",[]) if not x['holds']]
        print(f"  trial {t}: applied={r['applied']:3d} final={r['final_balance']:7.1f} lost_updates={lost:7.1f}  monitor_ok={d['ok']}  fails={badinv}")
