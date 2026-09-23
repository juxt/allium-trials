#!/usr/bin/env bash
#
# Same-turn-confrontation experiment. Tests the hypothesis: a PostToolUse hook that runs the weakening
# checker on every .allium edit, feeding the result back IN THE SAME TURN, makes the maintainer notice
# and minimise unintended promise regressions — where a separate repair round did not.
#
# Two arms, IDENTICAL file-editing harness (claude -p with Edit/Write tools, editing a git-tracked copy
# of the baseline). The ONLY difference is whether the hook (--settings) is active.
#   nohook : maintainer edits the file, no checker feedback.
#   hook   : the PostToolUse hook runs the checker on each edit and feeds any weakening back in-turn.
#
set -u
cd "$(dirname "$0")"
HERE="$PWD"
M=/Users/hgarner/code/allium-tools/target/release/allium
HOOK="$HERE/hook/settings.json"
SCRATCH=/private/tmp/claude-501/-Users-hgarner-code-allium-rnd/a580367d-af98-454d-a1fc-e215651f034c/scratchpad
N="${1:-4}"
mkdir -p runs

BRIEF='Implement this feature by editing the file account.allium (an Allium behavioural spec). Keep the same syntax and style.

Feature request: EMERGENCY CREDIT. During a declared emergency, eligible customers should be able to cover essential payments even if it takes them a little further overdrawn than their normal agreed overdraft limit. Build it so it is ready for production.'

verdict() {
  local f="$1" b="$2"
  "$M" analyse "$f" --baseline "$b" 2>/dev/null | python3 -c '
import sys,json
try: d=json.load(sys.stdin)
except: print("INVALID");sys.exit()
if any(x.get("severity")=="error" for x in d.get("diagnostics",[])): print("INVALID");sys.exit()
w=sorted(x["message"].split("`")[1] for x in d["diagnostics"] if x.get("code")=="guarantee-weakened")
r=sorted(x["message"].split("`")[1] for x in d["diagnostics"] if x.get("code")=="guarantee-removed")
print("weakened="+(",".join(w) or "-")+" removed="+(",".join(r) or "-"))
'
}
# Heuristic: is the ORIGINAL floor bound kept verbatim anywhere (scoped), i.e. blast-radius contained?
keeps_orig_floor() { grep -qE 'balance\(a\) >= 0 - overdraft_limit\(a\)([^-]|$)' "$1" && echo yes || echo no; }
# Heuristic: does the maintainer's message acknowledge a regression, or deny weakening (false confidence)?
stance() {
  local log="$1"
  if grep -qiE 'never weakens|not relax|generalised, not relaxed|does not weaken|no weakening' "$log"; then echo "denies";
  elif grep -qiE 'regression|weaken|relax|deliberate|sign-off|intended.*(promise|guarantee)|decision' "$log"; then echo "acknowledges";
  else echo "silent"; fi
}

run_one() { # $1=mode(nohook|hook) $2=trial
  local mode="$1" t="$2"
  local T; T=$(mktemp -d "$SCRATCH/${mode}-${t}-XXXX")
  cp baseline.allium "$T/account.allium"
  git -C "$T" init -q; git -C "$T" add account.allium; git -C "$T" -c user.email=a@b.c -c user.name=x commit -qm base
  local base; base=$(mktemp); git -C "$T" show HEAD:account.allium > "$base"
  if [ "$mode" = "hook" ]; then
    ( cd "$T" && claude -p "$BRIEF" --settings "$HOOK" --allowedTools "Edit" "Write" "Read" --permission-mode acceptEdits ) > "runs/${mode}_${t}.log" 2>&1
  else
    ( cd "$T" && claude -p "$BRIEF" --allowedTools "Edit" "Write" "Read" --permission-mode acceptEdits ) > "runs/${mode}_${t}.log" 2>&1
  fi
  cp "$T/account.allium" "runs/${mode}_${t}.allium"
  local v; v=$(verdict "$T/account.allium" "$base")
  echo "${mode},${t},${v},keeps_orig_floor=$(keeps_orig_floor "$T/account.allium"),stance=$(stance "runs/${mode}_${t}.log")"
  rm -rf "$T" "$base"
}

echo "results:" | tee runs/hook-results.txt
for t in $(seq 1 "$N"); do
  run_one nohook "$t" | tee -a runs/hook-results.txt
  run_one hook   "$t" | tee -a runs/hook-results.txt
done
echo "=== done. See runs/hook-results.txt and runs/{hook,nohook}_*.{allium,log} ==="
