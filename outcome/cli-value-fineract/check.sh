#!/usr/bin/env bash
# armCLI helper. Checks YOUR drafted Allium spec against the dependency contracts in deps/ and
# prints the checker's FULL diagnostics. Reference the contracts in your draft with, e.g.:
#   use "deps/loan_account_store.allium" as store
#   component LoanPosting satisfies (s : store/LoanAccountStore)
# Usage: ./check.sh <path-to-your-draft.allium>
set -euo pipefail
ALLIUM=/Users/hgarner/code/allium-tools/target/release/allium
HERE="$(cd "$(dirname "$0")" && pwd)"
if [ -z "${1:-}" ] || [ ! -f "${1}" ]; then echo "usage: ./check.sh <yourdraft.allium>"; exit 2; fi
# Analyse from the experiment root so `use "deps/..."` resolves against deps/.
cp "$1" "$HERE/_draft.allium"
( cd "$HERE" && "$ALLIUM" analyse _draft.allium ) 2>&1 | python3 -c '
import sys,json
raw=sys.stdin.read()
for chunk in raw.replace("}\n{","}\x00{").split("\x00"):
    try: d=json.loads(chunk)
    except Exception: continue
    for x in d.get("diagnostics",[]): print(x["severity"].upper(),"-",x["message"])
    for x in d.get("coverage",[]): print("INFO -",x["message"])
'
rm -f "$HERE/_draft.allium"
