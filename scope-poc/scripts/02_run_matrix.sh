#!/usr/bin/env bash
# Every scenario x every profile x RUNS_PER_PROFILE. One grouped submission per scenario.
# Usage: scripts/02_run_matrix.sh [label] [scenario ...]   label tags this round in submissions.log (default: round1)
source "$(dirname "$0")/common.sh"
source "$POC_DIR/profiles.env"
export SCOPE_PROJECT="$PROJECT_ID"
N="${RUNS_PER_PROFILE:-5}"
ROUND="${1:-round1}"; shift || true

if [ $# -gt 0 ]; then SCENARIOS=("$@"); else
  SCENARIOS=(); for f in "$POC_DIR"/scenarios/*.yaml; do SCENARIOS+=("$(basename "$f" .yaml)"); done
fi

VAR="[\"$P_COP_ON@$V_COP_ON\""
[ -n "$P_CC_OFF" ] && VAR+=",\"$P_CC_OFF@$V_CC_OFF\",\"$P_CC_ON@$V_CC_ON\""
VAR+="]"
echo "$VAR" > "$POC_DIR/.variations.json"

for s in "${SCENARIOS[@]}"; do
  echo "== [$ROUND] $s  (x$N per profile)"
  out=$(scope run submit -s "$POC_DIR/scenarios/$s.yaml" --profile "$P_COP_OFF@$V_COP_OFF" \
        --profile-variations-file "$POC_DIR/.variations.json" --count "$N" --no-stream --project "$PROJECT_ID" 2>&1) \
    || { echo "$out"; exit 1; }
  echo "$out"
  sub=$(echo "$out" | field "Submission:")
  echo "$(date -Iseconds) $s $sub $ROUND" >> "$POC_DIR/submissions.log"
done
echo "Logged to submissions.log. Watch the Runs page in the Portal."
