#!/usr/bin/env bash
# Grade one finished ledger.py against the 14 hidden features. Usage: ./score.sh <run_dir>
set -uo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
RUN="$1"
work=$(mktemp -d)
cp "$RUN/ledger.py" "$work/ledger.py"
cp "$D/oracle/test_features.py" "$work/"
( cd "$work" && python3 -m pytest test_features.py -q --no-header -rN 2>/dev/null | tail -3 )
# per-feature pass/fail
( cd "$work" && python3 -m pytest test_features.py -q --no-header 2>/dev/null | grep -oE "test_f[0-9]+_[a-z_]+ (PASS|FAIL)" ) 2>/dev/null || true
rm -rf "$work"
