#!/usr/bin/env bash
# Project + criteria + skill import/resolve + 4 profiles (agent x skill on/off), all pinned.
source "$(dirname "$0")/common.sh"
: "${SKILL_SOURCE:?Set SKILL_SOURCE (owner/repo) in poc.env}"
: "${COPILOT_MODEL:?Set COPILOT_MODEL in poc.env}"

echo "== Project"
PROJECT_ID=$(scope project create --name "Skill POC $(date +%Y-%m-%d)" --description "$SKILL_NAME uplift" --use | field "ID:")
export SCOPE_PROJECT="$PROJECT_ID"; echo "PROJECT_ID=$PROJECT_ID"

echo "== Criteria"
scope criteria import "$POC_DIR/criteria"

echo "== Skill"
SLUG="$SKILL_SOURCE/$SKILL_NAME"
scope skill import --source "$SKILL_SOURCE" --skill-name "$SKILL_NAME" --name "$SKILL_NAME" --project "$PROJECT_ID"
SKILL_REF=$(scope skill resolve -i "$SLUG" --project "$PROJECT_ID" | field "Ref:")
[ -n "$SKILL_REF" ] || { echo "Could not resolve skill revision for $SLUG"; exit 1; }
echo "Pinned skill revision: $SKILL_REF"

echo "== Profiles"
mk() { scope profile create --project "$PROJECT_ID" "$@" | field "ID:"; }
P_COP_OFF=$(mk -n "copilot-no-skill" -d "Copilot, no skill"   -w coder-acp-copilot -m "$COPILOT_MODEL")
P_COP_ON=$( mk -n "copilot-skill"    -d "Copilot + $SKILL_NAME" -w coder-acp-copilot -m "$COPILOT_MODEL" --skills "$SKILL_REF")
P_CC_OFF=""; P_CC_ON=""
if [ -n "${CLAUDE_MODEL:-}" ]; then
  P_CC_OFF=$(mk -n "claude-code-no-skill" -d "Claude Code, no skill"    -w coder-acp-claude-code -m "$CLAUDE_MODEL")
  P_CC_ON=$( mk -n "claude-code-skill"    -d "Claude Code + $SKILL_NAME" -w coder-acp-claude-code -m "$CLAUDE_MODEL" --skills "$SKILL_REF")
fi

cat > "$POC_DIR/profiles.env" <<ENV
PROJECT_ID=$PROJECT_ID
SKILL_SLUG=$SLUG
SKILL_REF=$SKILL_REF
P_COP_OFF=$P_COP_OFF
P_COP_ON=$P_COP_ON
P_CC_OFF=$P_CC_OFF
P_CC_ON=$P_CC_ON
# Versions used by 02_run_matrix.sh. 03_new_skill_version.sh bumps the *_ON ones.
V_COP_OFF=1
V_COP_ON=1
V_CC_OFF=1
V_CC_ON=1
ENV
cat "$POC_DIR/profiles.env"
