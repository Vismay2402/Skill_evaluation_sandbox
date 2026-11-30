#!/usr/bin/env bash
# Shared settings for the skill POC scripts. Put overrides in poc.env.
set -euo pipefail
POC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
[ -f "$POC_DIR/poc.env" ] && source "$POC_DIR/poc.env"
: "${SCOPE_REPO:?Set SCOPE_REPO to your microsoft/scope checkout}"
export SCOPE_API_URL="${SCOPE_API_URL:-http://localhost:3100}"
SKILL_NAME="${SKILL_NAME:-aws-lambda-python-standards}"
scope() { pnpm -s --dir "$SCOPE_REPO" cli "$@"; }
strip() { sed -E 's/\x1b\[[0-9;]*m//g'; }
# value after a "Label:" line in CLI output
field() { strip | awk -v k="$1" '$0 ~ k {print $NF; exit}'; }
