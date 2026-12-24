#!/usr/bin/env bash
# Arm A helper. Checks YOUR drafted Allium spec against the library contract your service depends on
# (LoanAccountStore) and prints ONLY the checker's diagnostics. You do NOT have the contract's source;
# this is the only way to see what it requires. Your draft MUST contain, near the top:
#     use "fineract_loan_store.allium" as store
#     component <YourName> satisfies (db : store/LoanAccountStore)
# Usage: ./check-against-store.sh path/to/yourdraft.allium
set -euo pipefail
ALLIUM=/Users/hgarner/code/allium-tools/target/release/allium
HERE="$(cd "$(dirname "$0")" && pwd)"
HIDDEN="$HERE/_hidden"
if [ -z "${1:-}" ] || [ ! -f "${1}" ]; then echo "usage: ./check-against-store.sh <yourdraft.allium>"; exit 2; fi
cp "$1" "$HIDDEN/_arma_draft.allium"
( cd "$HIDDEN" && "$ALLIUM" analyse fineract_loan_store.allium _arma_draft.allium ) 2>&1 | python3 -c '
import sys, json
raw = sys.stdin.read()
# the CLI prints one JSON object per input file; show diagnostics from the consumer object
shown = False
for chunk in raw.replace("}\n{", "}\x00{").split("\x00"):
    try:
        d = json.loads(chunk)
    except Exception:
        continue
    for x in d.get("diagnostics", []):
        print(x["severity"].upper(), "-", x["message"]); shown = True
    for x in d.get("coverage", []):
        print("INFO -", x["message"]); shown = True
if not shown:
    print(raw)
'
rm -f "$HIDDEN/_arma_draft.allium"
