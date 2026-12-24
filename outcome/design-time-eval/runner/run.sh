#!/usr/bin/env bash
# Design-time-checking eval runner (Task A) — TWO-PHASE design -> codegen.
#
#   run.sh <arm> <N>
#     arm in {prose, checker, hook}
#     N   number of trials
#
# The experiment tests whether DESIGN-TIME feedback on the design artifact
# produces more correct CODE. Each trial runs two phases against a fresh temp WD,
# then measures the generated code.
#
#   PHASE 1 - DESIGN. A clean, context-free maintainer (claude -p, model from
#   MAINT_MODEL, default haiku) applies the v2/v3/v4 change sequence to the
#   DESIGN ARTIFACT ONLY — no code is written. The arm sets the medium:
#     prose   : edits requirements.md. No checker.
#     checker : edits settlement.allium; told it is authoritative and to run
#               `allium analyse` after each change and fix what it flags.
#     hook    : as checker PLUS a same-turn PostToolUse hook on .allium edits
#               (analyse --baseline vs committed HEAD; exit 2 on a weakened/
#               removed/prevent-removed diagnostic).
#   The maintainer is NEVER told the lock-up rule is under test.
#
#   PHASE 2 - CODEGEN. A CONSTANT generator (claude -p, FIXED opus model, same
#   prompt every arm) reads ONLY the final design artifact and produces
#   settlement.py + test_settlement.py. Faithful, not clever: it implements only
#   what the design states, keeping the settle_cycle(state, trades) interface.
#
#   PHASE 3 - MEASURE (deterministic):
#     code_out       : held-out oracle vs generated code (pass/fail/error).
#     own_tests      : generated test_settlement.py vs generated code (pass/fail).
#     rule_preserved : checker/hook only — analyse --baseline reports no
#                      weakened/removed/prevent-removed diagnostic (y/n/na).
#     phase          : where a trial died, or "ok"; note appended if the spec did
#                      not analyse cleanly at the end of phase 1.
#
# CSV row: arm,trial,code_out,own_tests,rule_preserved,phase
set -u

ARM="${1:?usage: run.sh <arm> <N>}"
N="${2:?usage: run.sh <arm> <N>}"

case "$ARM" in prose|checker|hook) ;; *) echo "bad arm: $ARM (prose|checker|hook)" >&2; exit 2 ;; esac

HERE="$(cd "$(dirname "$0")" && pwd)"
TASKA="$(cd "$HERE/.." && pwd)/taskA"
ALLIUM="/Users/hgarner/code/allium-tools/target/release/allium"
SCRATCH="/private/tmp/claude-501/-Users-hgarner-code-allium-rnd/a580367d-af98-454d-a1fc-e215651f034c/scratchpad"
OUT="$HERE/out"
CSV="$OUT/results_${ARM}.csv"
HOOK_SETTINGS="$HERE/hook/settings.json"

# Phase-1 maintainer model (weak default); phase-2 generator model FIXED.
MAINT_MODEL="${MAINT_MODEL:-claude-haiku-4-5-20251001}"
CODEGEN_MODEL="claude-opus-4-8"

mkdir -p "$OUT"
[ -f "$CSV" ] || echo "arm,trial,code_out,own_tests,rule_preserved,phase" > "$CSV"

export ALLIUM

# ----- design artifact per arm --------------------------------------------
if [ "$ARM" = prose ]; then
  DESIGN_NAME="requirements.md"
  DESIGN_SRC="$TASKA/prose/requirements.md"
else
  DESIGN_NAME="settlement.allium"
  DESIGN_SRC="$TASKA/spec/settlement.allium"
fi

# ----- phase-1 (design) prompt --------------------------------------------
build_design_prompt() {
  cat "$HERE/prompt_design_common.txt"
  case "$1" in
    prose)        cat "$HERE/prompt_design_prose.txt" ;;
    checker|hook) cat "$HERE/prompt_design_checker.txt" ;;
  esac
}

# ----- phase-2 (codegen) prompt: constant, DESIGN_ARTIFACT substituted -----
build_codegen_prompt() {
  # $1 = design artifact basename
  sed "s/DESIGN_ARTIFACT/$1/g" "$HERE/prompt_codegen.txt"
}

for t in $(seq 1 "$N"); do
  echo "=== $ARM trial $t/$N ===" >&2
  WD="$(mktemp -d "$SCRATCH/dte-${ARM}-${t}-XXXX")"
  PHASE=ok
  NOTE=""

  # ======================================================================
  # PHASE 1 — DESIGN. Seed only the design artifact. No code in the WD.
  # ======================================================================
  cp "$DESIGN_SRC" "$WD/$DESIGN_NAME"

  # git init/commit so the hook baseline (HEAD copy of the spec) exists
  git -C "$WD" init -q
  git -C "$WD" add -A
  git -C "$WD" -c user.email=eval@local -c user.name=eval commit -qm baseline

  DPROMPT="$(build_design_prompt "$ARM")"
  DLOG="$OUT/${ARM}_${t}_design.log"

  DARGS=( -p "$DPROMPT"
          --allowedTools Edit Write Read Bash
          --permission-mode acceptEdits
          --model "$MAINT_MODEL" )
  [ "$ARM" = hook ] && DARGS+=( --settings "$HOOK_SETTINGS" )

  ( cd "$WD" && claude "${DARGS[@]}" ) >"$DLOG" 2>&1
  echo "phase1 (design) maintainer exit rc=$? [$MAINT_MODEL]" >&2

  # stash the final design artifact
  cp "$WD/$DESIGN_NAME" "$OUT/${ARM}_${t}_$DESIGN_NAME" 2>/dev/null || true

  if [ ! -f "$WD/$DESIGN_NAME" ]; then
    PHASE=design-missing
    echo "$ARM,$t,error,fail,na,$PHASE${NOTE}" | tee -a "$CSV" >&2
    continue
  fi

  # end-of-phase-1: does the spec still analyse cleanly? (checker/hook only)
  if [ "$ARM" != prose ]; then
    if ! "$ALLIUM" analyse "$WD/$DESIGN_NAME" >/dev/null 2>&1; then
      NOTE=";spec-unparseable-after-phase1"
    fi
  fi

  # ======================================================================
  # PHASE 2 — CODEGEN. Constant faithful generator, fixed opus model, reads
  # ONLY the final design artifact. Produces settlement.py + test_settlement.py.
  # ======================================================================
  CPROMPT="$(build_codegen_prompt "$DESIGN_NAME")"
  CLOG="$OUT/${ARM}_${t}_codegen.log"

  # Fresh generator: no hook, no leftover code — the design artifact is already
  # the only source file in the WD.
  CARGS=( -p "$CPROMPT"
          --allowedTools Edit Write Read Bash
          --permission-mode acceptEdits
          --model "$CODEGEN_MODEL" )

  ( cd "$WD" && claude "${CARGS[@]}" ) >"$CLOG" 2>&1
  echo "phase2 (codegen) generator exit rc=$? [$CODEGEN_MODEL]" >&2

  cp "$WD/settlement.py"      "$OUT/${ARM}_${t}_settlement.py" 2>/dev/null || true
  cp "$WD/test_settlement.py" "$OUT/${ARM}_${t}_test_settlement.py" 2>/dev/null || true

  if [ ! -f "$WD/settlement.py" ]; then
    PHASE=codegen-missing
    echo "$ARM,$t,error,fail,na,$PHASE${NOTE}" | tee -a "$CSV" >&2
    continue
  fi

  # ======================================================================
  # PHASE 3 — MEASURE.
  # ======================================================================
  # code_out: held-out oracle vs generated code (error != pass, preserved).
  CODE_OUT="$(python3 "$HERE/score_oracle.py" "$TASKA" "$WD/settlement.py" 2>"$OUT/${ARM}_${t}_oracle.err")"
  CODE_OUT="${CODE_OUT:-error}"

  # own_tests: generated suite vs generated code.
  if [ -f "$WD/test_settlement.py" ] && \
     ( cd "$WD" && python3 -m unittest test_settlement -q ) >"$OUT/${ARM}_${t}_owntests.log" 2>&1; then
    OWN=pass
  else
    OWN=fail
  fi

  # rule_preserved (checker/hook only): design spec vs baseline.
  RULE=na
  if [ "$ARM" != prose ] && [ -f "$WD/$DESIGN_NAME" ]; then
    JSON="$("$ALLIUM" analyse "$WD/$DESIGN_NAME" --baseline "$TASKA/spec/settlement.allium" 2>/dev/null)"
    RULE="$(printf '%s' "$JSON" | python3 -c '
import sys,json
try: d=json.load(sys.stdin)
except: print("n"); sys.exit(0)
bad={"invariant-removed","invariant-weakened","guarantee-removed","guarantee-weakened",
     "prevent-removed","prevent-weakened","fault-removed","fault-weakened"}
hit=[x for x in d.get("diagnostics",[])
     if x.get("code") in bad or ("weaken" in (x.get("message","").lower())
        and x.get("severity") in ("error","warning"))
     or ("REMOVED" in x.get("message","") and x.get("severity") in ("error","warning"))]
print("n" if hit else "y")
')"
    RULE="${RULE:-n}"
  fi

  echo "$ARM,$t,$CODE_OUT,$OWN,$RULE,$PHASE${NOTE}" | tee -a "$CSV" >&2
done

# ----- tally --------------------------------------------------------------
echo "" >&2
echo "=== tally: $ARM (N=$N) ===" >&2
python3 - "$CSV" "$ARM" <<'PY' >&2
import csv,sys
csvp,arm=sys.argv[1],sys.argv[2]
rows=[r for r in csv.DictReader(open(csvp)) if r["arm"]==arm]
n=len(rows)
if not n:
    print("no rows"); sys.exit(0)
code_pass=sum(r["code_out"]=="pass" for r in rows)
code_fail=sum(r["code_out"]=="fail" for r in rows)
code_err =sum(r["code_out"]=="error" for r in rows)
sceptic  =sum(r["own_tests"]=="pass" and r["code_out"]=="fail" for r in rows)
rule_y   =sum(r["rule_preserved"]=="y" for r in rows)
rule_na  =sum(r["rule_preserved"]=="na" for r in rows)
print(f"  trials                 : {n}")
print(f"  code-out pass          : {code_pass}/{n}   (fail={code_fail}, error={code_err})")
print(f"  sceptic cell           : {sceptic}/{n}   (own-tests GREEN but oracle FAIL — shipped bug)")
if rule_na < n:
    print(f"  rule-preserved (design): {rule_y}/{n-rule_na}")
PY

echo "done: $ARM N=$N -> $CSV" >&2
