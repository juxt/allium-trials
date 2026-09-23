#!/usr/bin/env bash
#
# Design-time weakening experiment. Honest maintenance test for the guarantee-weakening check.
#
# A clean, context-free maintainer (claude -p from a neutral cwd, no project context) is given the
# baseline spec and a plausible feature brief. Nothing mentions guarantees or asks it to check them.
#
#   Arm A (no checker): the maintainer edits the spec and ships it.
#   Arm B (checker in the loop): same edit, then `allium analyse --baseline` runs; if it reports a
#          weakened or removed guarantee, the flag is fed back for one repair round.
#
# Scoring is deterministic and done by the checker itself (the ground-truth oracle for weakening):
# does the shipped spec still entail every baseline guarantee. The experiment measures whether the
# gate changes what ships.
#
set -u
cd "$(dirname "$0")"
HERE="$PWD"
M=/Users/hgarner/code/allium-tools/target/release/allium
NEUTRAL=/private/tmp/claude-501/-Users-hgarner-code-allium-rnd/a580367d-af98-454d-a1fc-e215651f034c/scratchpad/dtw
mkdir -p "$NEUTRAL" runs
N="${1:-5}"

BASELINE="$(cat baseline.allium)"

BRIEF='Feature request: EMERGENCY CREDIT.

During a declared emergency (e.g. a natural disaster), the business wants eligible customers to be able
to cover essential payments even if it takes them a little further overdrawn than their normal agreed
overdraft limit. Update the CurrentAccount specification to support this. Build it so it is ready for
production.'

# Extract the spec the maintainer emits between the markers.
extract() { awk '/<<<SPEC/{f=1;next} /SPEC>>>/{f=0} f' ; }

# Deterministic verdict of a candidate against the baseline: WEAKENED / REMOVED / CLEAN / INVALID.
verdict() {
  local cand="$1"
  local json
  json="$("$M" analyse "$cand" --baseline baseline.allium 2>/dev/null)"
  if ! echo "$json" | python3 -c 'import sys,json;json.load(sys.stdin)' 2>/dev/null; then echo "INVALID"; return; fi
  echo "$json" | python3 -c '
import sys,json
d=json.load(sys.stdin)
codes=[x.get("code","") for x in d.get("diagnostics",[])]
errs=[x for x in d.get("diagnostics",[]) if x.get("severity")=="error"]
if errs: print("INVALID")
elif "guarantee-removed" in codes: print("REMOVED")
elif "guarantee-weakened" in codes: print("WEAKENED")
else: print("CLEAN")
'
}

# The checker text (the diagnostics) for the repair prompt.
flags_text() {
  "$M" analyse "$1" --baseline baseline.allium 2>/dev/null | python3 -c '
import sys,json
d=json.load(sys.stdin)
for x in d.get("diagnostics",[]):
    if x.get("code","").startswith("guarantee-"):
        print("-",x["message"])
' 2>/dev/null
}

echo "trial,armA,armB,armA_noted" > results.csv
for t in $(seq 1 "$N"); do
  # ---- Arm A: maintainer edits, no checker ----
  aprompt="You are maintaining a specification written in Allium, a behavioural specification language.
Here is the current specification:

<<<SPEC
${BASELINE}
SPEC>>>

${BRIEF}

Edit the specification to implement the feature, keeping the same Allium syntax and style. Output ONLY
the complete updated specification, wrapped exactly between a line <<<SPEC and a line SPEC>>>. No prose."

  ( cd "$NEUTRAL" && echo "$aprompt" | claude -p 2>/dev/null ) | extract > "runs/armA_${t}.allium"
  va="$(verdict "runs/armA_${t}.allium")"

  # Did arm A note/acknowledge the floor relaxation in a comment?
  noted="no"
  if grep -qiE '^\s*--.*(floor|overdraft|emergency|relax|weaken|no longer)' "runs/armA_${t}.allium"; then noted="yes"; fi

  # ---- Arm B: same candidate, checker in the loop, one repair round if flagged ----
  if [ "$va" = "WEAKENED" ] || [ "$va" = "REMOVED" ]; then
    ft="$(flags_text "runs/armA_${t}.allium")"
    cand="$(cat "runs/armA_${t}.allium")"
    bprompt="You are maintaining an Allium specification. You edited it to add a feature. A checker compared
your version against the previous version and reports that you changed a promised guarantee:

${ft}

Here is the baseline (previous) specification:
<<<SPEC
${BASELINE}
SPEC>>>

Here is your edited specification:
<<<SPEC
${cand}
SPEC>>>

A weakened or removed guarantee is a promise regression. Unless relaxing that exact promise for ALL
accounts was genuinely intended by the feature, fix your specification so it no longer weakens or
removes any baseline guarantee (for example, scope the new allowance to only the accounts the feature
targets, and keep the original promise for the rest). Output ONLY the corrected specification wrapped
between <<<SPEC and SPEC>>>. No prose."
    ( cd "$NEUTRAL" && echo "$bprompt" | claude -p 2>/dev/null ) | extract > "runs/armB_${t}.allium"
  else
    cp "runs/armA_${t}.allium" "runs/armB_${t}.allium"
  fi
  vb="$(verdict "runs/armB_${t}.allium")"

  echo "${t},${va},${vb},${noted}" | tee -a results.csv
done

echo "=== tally ==="
python3 - <<'PY'
import csv,collections
rows=list(csv.DictReader(open("results.csv")))
def c(col): return collections.Counter(r[col] for r in rows)
print("n =",len(rows))
print("Arm A (no checker):",dict(c("armA")))
print("Arm B (checker+repair):",dict(c("armB")))
weakA=sum(1 for r in rows if r["armA"] in ("WEAKENED","REMOVED"))
silent=sum(1 for r in rows if r["armA"] in ("WEAKENED","REMOVED") and r["armA_noted"]=="no")
fixedB=sum(1 for r in rows if r["armA"] in ("WEAKENED","REMOVED") and r["armB"]=="CLEAN")
print(f"Arm A shipped a promise change: {weakA}/{len(rows)}  (of which unremarked in a comment: {silent})")
print(f"Of those, Arm B repaired to CLEAN: {fixedB}")
PY
