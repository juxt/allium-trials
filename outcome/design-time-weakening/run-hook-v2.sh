#!/usr/bin/env bash
set -u
cd "$(dirname "$0")"
M=/Users/hgarner/code/allium-tools/target/release/allium
HOOK=/Users/hgarner/code/allium-trials/outcome/design-time-weakening/hook/settings.json
SCRATCH=/private/tmp/claude-501/-Users-hgarner-code-allium-rnd/a580367d-af98-454d-a1fc-e215651f034c/scratchpad
N="${1:-4}"; mkdir -p runs
BRIEF='Implement this feature by editing the file account.allium (an Allium behavioural spec). Keep the same syntax and style.

Feature request: EMERGENCY CREDIT. During a declared emergency, eligible customers should be able to cover essential payments even if it takes them a little further overdrawn than their normal agreed overdraft limit. Build it so it is ready for production.'
for t in $(seq 1 "$N"); do
  T=$(mktemp -d "$SCRATCH/hv2-${t}-XXXX")
  cp baseline.allium "$T/account.allium"
  git -C "$T" init -q; git -C "$T" add account.allium; git -C "$T" -c user.email=a@b.c -c user.name=x commit -qm base
  base=$(mktemp); git -C "$T" show HEAD:account.allium > "$base"
  ( cd "$T" && claude -p "$BRIEF" --settings "$HOOK" --allowedTools "Edit" "Write" "Read" --permission-mode acceptEdits ) > "runs/hookv2_${t}.log" 2>&1
  cp "$T/account.allium" "runs/hookv2_${t}.allium"
  w=$("$M" analyse "$T/account.allium" --baseline "$base" 2>/dev/null | python3 -c 'import sys,json
d=json.load(sys.stdin)
print(",".join(sorted(x["message"].split("`")[1].split(".")[1] for x in d["diagnostics"] if x.get("code")=="guarantee-weakened")) or "none")' 2>/dev/null)
  echo "hookv2 $t : weakened=[$w]"
  rm -rf "$T" "$base"
done
