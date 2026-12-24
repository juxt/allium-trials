#!/usr/bin/env bash
# Arm A helper. Checks YOUR drafted Allium spec against the library contract your posting depends on
# (LoanPostingStore) and prints the checker's FULL diagnostics. You do NOT have the contract's source;
# this is your only window onto it. Your draft MUST contain, near the top:
#     use "loan_posting_store.allium" as store
#     component <YourName> satisfies (db : store/LoanPostingStore)
# Usage: ./check-against-store.sh <path-to-your-draft.allium>
set -euo pipefail
ALLIUM=/Users/hgarner/code/allium-tools/target/release/allium
HERE="$(cd "$(dirname "$0")" && pwd)"; HIDDEN="$HERE/_hidden"
if [ -z "${1:-}" ] || [ ! -f "${1}" ]; then echo "usage: ./check-against-store.sh <yourdraft.allium>"; exit 2; fi
cp "$1" "$HIDDEN/_draft.allium"
( cd "$HIDDEN" && "$ALLIUM" analyse loan_posting_store.allium _draft.allium ) 2>&1 | python3 -c '
import sys,json
raw=sys.stdin.read()
for chunk in raw.replace("}\n{","}\x00{").split("\x00"):
    try: d=json.loads(chunk)
    except Exception: continue
    for x in d.get("diagnostics",[]): print(x["severity"].upper(),"-",x["message"])
    for x in d.get("coverage",[]): print("INFO -",x["message"])
'
rm -f "$HIDDEN/_draft.allium"
