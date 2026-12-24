import sys, subprocess, json
sys.path.insert(0, ".")
import transfers as T
ALL="/Users/hgarner/code/allium-tools/target/debug/allium"
SPEC="/Users/hgarner/code/allium-trials/outcome/cobol-spike/demo/conservation.allium"
LABEL={True:"GUARDED  (XFRFUN lock ordering + row locks)", False:"UNGUARDED (misconfig: no row locks)"}
for guarded in (True, False):
    print(f"\n### {LABEL[guarded]} ###")
    for trial in range(3):
        r=T.run(guarded=guarded, seed0=1+trial*100)
        tf=f"/tmp/xfr_{'g' if guarded else 'u'}_{trial}.trace"; T.write_trace(r, tf)
        d=json.loads(subprocess.run([ALL,"monitor",SPEC,tf,"--tol","0.005"],capture_output=True,text=True).stdout)
        w=""
        for x in d.get("results",[]):
            if not x["holds"]: w=" | "+x["witness"][:52]
        lost=round(r['final_total']-r['initial_total'],2)
        print(f"  trial {trial}: {r['n']} transfers, final={r['final_total']:.0f} lost_updates={lost:+.0f}  "
              f"monitor_ok={d['ok']}{w}")
