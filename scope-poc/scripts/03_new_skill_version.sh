#!/usr/bin/env bash
# After you push an improved SKILL.md: resolve the new commit and create v2 of the *-skill profiles.
# The no-skill profiles stay on their version so the baseline is unchanged.
source "$(dirname "$0")/common.sh"
source "$POC_DIR/profiles.env"
export SCOPE_PROJECT="$PROJECT_ID"

NEW_REF=$(scope skill resolve -i "$SKILL_SLUG" --project "$PROJECT_ID" | field "Ref:")
[ "$NEW_REF" != "$SKILL_REF" ] || { echo "Skill commit unchanged ($SKILL_REF). Push your SKILL.md change first."; exit 1; }
echo "New skill revision: $NEW_REF"

ver() { scope profile version create -i "$1" -w "$2" -m "$3" --skills "$NEW_REF" --project "$PROJECT_ID" | strip | sed -nE 's/.*Version v([0-9]+) created.*/\1/p'; }
NV_COP=$(ver "$P_COP_ON" coder-acp-copilot "$COPILOT_MODEL")
sed -i.bak -E "s/^V_COP_ON=.*/V_COP_ON=$NV_COP/" "$POC_DIR/profiles.env"
if [ -n "$P_CC_ON" ]; then
  NV_CC=$(ver "$P_CC_ON" coder-acp-claude-code "$CLAUDE_MODEL")
  sed -i.bak -E "s/^V_CC_ON=.*/V_CC_ON=$NV_CC/" "$POC_DIR/profiles.env"
fi
sed -i.bak -E "s|^SKILL_REF=.*|SKILL_REF=$NEW_REF|" "$POC_DIR/profiles.env"
echo "Updated profiles.env:"; cat "$POC_DIR/profiles.env"
echo "Now run: bash scripts/02_run_matrix.sh round2"
