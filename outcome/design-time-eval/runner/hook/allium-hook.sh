#!/usr/bin/env bash
# PostToolUse hook for the design-time-eval (Task A) `hook` arm.
#
# After an Edit/Write/MultiEdit to a .allium file, run the Allium checker and,
# if the file is git-tracked, compare its guarantees to the committed (HEAD)
# version. The tracked file IS the spec (settlement.allium). If a guarantee is
# weakened/removed/prevent-removed etc., print it to stderr and exit 2 — Claude
# Code feeds that back to the model IN THE SAME TURN, so the maintainer is
# confronted with the consequence of the spec edit it just made.
set -u
input=$(cat)
file=$(printf '%s' "$input" | python3 -c 'import sys,json;print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))' 2>/dev/null)
case "$file" in *.allium) ;; *) exit 0 ;; esac
[ -f "$file" ] || exit 0
ALLIUM="${ALLIUM:-/Users/hgarner/code/allium-tools/target/release/allium}"

dir=$(dirname "$file"); base=$(basename "$file")
if git -C "$dir" rev-parse --show-toplevel >/dev/null 2>&1 && git -C "$dir" cat-file -e "HEAD:./$base" 2>/dev/null; then
  tmp=$(mktemp "${TMPDIR:-/tmp}/allium-base-XXXXXX.allium")
  git -C "$dir" show "HEAD:./$base" > "$tmp" 2>/dev/null
  json=$("$ALLIUM" analyse "$file" --baseline "$tmp" 2>/dev/null)
  rm -f "$tmp"
else
  json=$("$ALLIUM" analyse "$file" 2>/dev/null)
fi

msg=$(printf '%s' "$json" | python3 -c '
import sys,json
try: d=json.load(sys.stdin)
except: sys.exit(0)
flag=[x for x in d.get("diagnostics",[]) if x.get("severity") in ("error","warning")]
if not flag: sys.exit(0)
print("Allium checker: your edit changed promised guarantees, compared against the committed version:")
for x in flag: print("  ["+x.get("severity","")+"] "+x.get("code","")+": "+x.get("message",""))
print("")
print("A weakened or removed guarantee is a promise regression, and it is invisible to every other check.")
print("You may NOT approve a relaxation on your own authority. For EACH guarantee listed above, do one of:")
print("  (a) Restructure so the ORIGINAL promise still holds. A weakened guarantee usually means the change")
print("      belongs in the VALUE the guarantee ranges over, not in the guarantee itself.")
print("  (b) Only if the feature genuinely requires relaxing THAT specific promise, give the feature-specific")
print("      reason and STOP for human sign-off. Do not treat your own justification as approval.")
print("Check each guarantee on its own: if one was changed by rote substitution and the feature does not")
print("actually reach that case, it was not required — restore it.")
')
if [ -n "$msg" ]; then printf '%s\n' "$msg" >&2; exit 2; fi
exit 0
