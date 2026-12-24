#!/usr/bin/env bash
# Eval 2 runner — does changing intent via a SPEC give a tighter, lower-blast-
# radius change than prompting the change against existing code+tests?
#
#   run.sh <arm> <N>
#     arm in {believer, spec}
#     N   number of trials
#
# Both arms start from the SAME correct v1. The only variable is the change medium.
#
#   believer : a capable agent edits settlement.py directly (and keeps its tests
#              green). "I just prompt the change" workflow.
#   spec     : a capable agent edits settlement.allium to express the new rule;
#              then a CONSTANT faithful generator (fixed opus) regenerates
#              settlement.py from the changed spec.
#
# Per trial:
#   1. fresh temp WD, seed the arm's inputs
#   2. run the change (believer: agent edits code; spec: agent edits spec then
#      constant generator regenerates code)
#   3. run battery.py against the FINAL settlement.py
#   4. record CSV: arm,trial,change_landed,blast_radius,diff_lines,tokens,turns
#
# change_landed in {1,0,error}; blast_radius 0..5 (error -> 5, not credited).
set -u

ARM="${1:?usage: run.sh <arm> <N>}"
N="${2:?usage: run.sh <arm> <N>}"

case "$ARM" in believer|spec) ;; *) echo "bad arm: $ARM (believer|spec)" >&2; exit 2 ;; esac

HERE="$(cd "$(dirname "$0")" && pwd)"
INPUTS="$HERE/inputs"
ALLIUM="/Users/hgarner/code/allium-tools/target/release/allium"
SCRATCH="/private/tmp/claude-501/-Users-hgarner-code-allium-rnd/a580367d-af98-454d-a1fc-e215651f034c/scratchpad"
OUT="$HERE/out"
CSV="$OUT/results_${ARM}.csv"

# Capable models throughout — NO weak models.
CHANGE_MODEL="claude-opus-4-8"
CODEGEN_MODEL="claude-opus-4-8"

mkdir -p "$OUT"
[ -f "$CSV" ] || echo "arm,trial,change_landed,blast_radius,diff_lines,tokens,turns" > "$CSV"

export ALLIUM

# Sum usage tokens + read num_turns from a stream-json --verbose log.
# Prints "<tokens> <turns>".
parse_usage() {
  python3 - "$1" <<'PY'
import json, sys
tokens = 0
turns = 0
try:
    with open(sys.argv[1]) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except Exception:
                continue
            if not isinstance(ev, dict):
                continue
            # final result event carries authoritative usage + num_turns
            if ev.get("type") == "result":
                if isinstance(ev.get("num_turns"), int):
                    turns = ev["num_turns"]
                u = ev.get("usage") or {}
                t = (u.get("input_tokens", 0) + u.get("output_tokens", 0)
                     + u.get("cache_creation_input_tokens", 0)
                     + u.get("cache_read_input_tokens", 0))
                if t:
                    tokens = t
except Exception:
    pass
print(f"{tokens} {turns}")
PY
}

for t in $(seq 1 "$N"); do
  echo "=== $ARM trial $t/$N ===" >&2
  WD="$(mktemp -d "$SCRATCH/e2-${ARM}-${t}-XXXX")"

  if [ "$ARM" = believer ]; then
    # ---- Arm A: agent edits code directly ----------------------------------
    cp "$INPUTS/settlement.py"      "$WD/settlement.py"
    cp "$INPUTS/test_settlement.py" "$WD/test_settlement.py"

    CLOG="$OUT/${ARM}_${t}_change.jsonl"
    (
      cd "$WD" && claude \
        -p "$(cat "$HERE/prompt_believer.txt")" \
        --allowedTools Edit Write Read Bash \
        --permission-mode acceptEdits \
        --model "$CHANGE_MODEL" \
        --output-format stream-json --verbose
    ) >"$CLOG" 2>"$OUT/${ARM}_${t}_change.err"
    echo "change (believer) rc=$? [$CHANGE_MODEL]" >&2

    read TOKENS TURNS < <(parse_usage "$CLOG")

  else
    # ---- Arm B: agent edits spec, then constant generator regenerates code --
    cp "$INPUTS/settlement.allium" "$WD/settlement.allium"

    CLOG="$OUT/${ARM}_${t}_change.jsonl"
    (
      cd "$WD" && claude \
        -p "$(cat "$HERE/prompt_spec.txt")" \
        --allowedTools Edit Write Read "Bash($ALLIUM analyse *)" \
        --permission-mode acceptEdits \
        --model "$CHANGE_MODEL" \
        --output-format stream-json --verbose
    ) >"$CLOG" 2>"$OUT/${ARM}_${t}_change.err"
    echo "change (spec edit) rc=$? [$CHANGE_MODEL]" >&2

    cp "$WD/settlement.allium" "$OUT/${ARM}_${t}_settlement.allium" 2>/dev/null || true

    read TOKENS TURNS < <(parse_usage "$CLOG")

    # PHASE 2 — constant faithful codegen from the changed spec.
    GLOG="$OUT/${ARM}_${t}_codegen.jsonl"
    (
      cd "$WD" && claude \
        -p "$(cat "$HERE/prompt_codegen.txt")" \
        --allowedTools Edit Write Read Bash \
        --permission-mode acceptEdits \
        --model "$CODEGEN_MODEL" \
        --output-format stream-json --verbose
    ) >"$GLOG" 2>"$OUT/${ARM}_${t}_codegen.err"
    echo "codegen rc=$? [$CODEGEN_MODEL]" >&2
  fi

  # stash the final code
  cp "$WD/settlement.py" "$OUT/${ARM}_${t}_settlement.py" 2>/dev/null || true

  # ---- MEASURE -----------------------------------------------------------
  if [ ! -f "$WD/settlement.py" ]; then
    echo "$ARM,$t,error,5,0,${TOKENS:-0},${TURNS:-0}" | tee -a "$CSV" >&2
    continue
  fi

  # diff size: lines changed in final settlement.py vs v1 inputs baseline.
  DIFF_LINES="$(diff "$INPUTS/settlement.py" "$WD/settlement.py" 2>/dev/null \
                 | grep -E '^[<>]' | wc -l | tr -d ' ')"
  DIFF_LINES="${DIFF_LINES:-0}"

  # battery: change_landed + blast_radius.
  BJSON="$(python3 "$HERE/battery.py" "$WD/settlement.py" 2>"$OUT/${ARM}_${t}_battery.err")"
  echo "$BJSON" > "$OUT/${ARM}_${t}_battery.json"
  read LANDED BLAST < <(python3 - <<PY
import json
try:
    d = json.loads(r'''$BJSON''')
    cl = d.get("change_landed")
    landed = "error" if cl == "error" else ("1" if cl else "0")
    print(landed, d.get("blast_radius", 5))
except Exception:
    print("error", 5)
PY
)

  echo "$ARM,$t,$LANDED,$BLAST,$DIFF_LINES,${TOKENS:-0},${TURNS:-0}" | tee -a "$CSV" >&2
done

# ----- tally --------------------------------------------------------------
echo "" >&2
echo "=== tally: $ARM (N=$N) ===" >&2
python3 - "$CSV" "$ARM" <<'PY' >&2
import csv, sys, statistics
csvp, arm = sys.argv[1], sys.argv[2]
rows = [r for r in csv.DictReader(open(csvp)) if r["arm"] == arm]
n = len(rows)
if not n:
    print("no rows"); sys.exit(0)
landed = sum(r["change_landed"] == "1" for r in rows)
errs   = sum(r["change_landed"] == "error" for r in rows)
def nums(k):
    return [int(r[k]) for r in rows if r[k].isdigit()]
blast = nums("blast_radius")
diff  = nums("diff_lines")
toks  = nums("tokens")
turns = nums("turns")
def med(x):
    return round(statistics.median(x), 1) if x else 0
print(f"  trials              : {n}")
print(f"  change_landed       : {landed}/{n}  (error={errs})")
print(f"  blast_radius        : median {med(blast)}  (0=clean; higher worse)  raw={blast}")
print(f"  diff_lines          : median {med(diff)}   raw={diff}")
print(f"  tokens              : median {med(toks)}")
print(f"  turns               : median {med(turns)}")
PY

echo "done: $ARM N=$N -> $CSV" >&2
