#!/usr/bin/env bash
set -euo pipefail

# Pre-approved rollback script (allowed by .claude/hooks/release_gate.py).
# Redeploys the previous known-good commit SHA and verifies /api/health.
#
# Usage:
#   ./scripts/rollback.sh [previous_sha]
#
# Required env vars for remote execution (optional during local dry-run):
#   DEPLOY_HOST, DEPLOY_USER, DEPLOY_DIR, APP_PUBLIC_URL

TARGET_SHA="${1:-}"

if [[ -z "$TARGET_SHA" ]]; then
  if [[ -f ".last_good_sha" ]]; then
    TARGET_SHA="$(tr -d '[:space:]' < .last_good_sha)"
  elif command -v git >/dev/null 2>&1 && git rev-parse HEAD~1 >/dev/null 2>&1; then
    TARGET_SHA="$(git rev-parse HEAD~1)"
  fi
fi

if [[ -z "$TARGET_SHA" ]]; then
  echo "ERROR: No target SHA provided and no .last_good_sha / HEAD~1 found." >&2
  exit 1
fi

echo "==> Rollback target SHA: ${TARGET_SHA}"

if [[ "${DRY_RUN:-0}" == "1" ]]; then
  echo "DRY_RUN=1: Would redeploy IMAGE_TAG=${TARGET_SHA} and verify /api/health"
  exit 0
fi

if [[ -z "${DEPLOY_HOST:-}" || -z "${DEPLOY_USER:-}" || -z "${DEPLOY_DIR:-}" ]]; then
  echo "ERROR: DEPLOY_HOST, DEPLOY_USER, and DEPLOY_DIR must be set for a live rollback (use DRY_RUN=1 to rehearse)." >&2
  exit 1
fi

SSH_OPTS=(-o StrictHostKeyChecking=yes)
if [[ -n "${DEPLOY_SSH_KEY_PATH:-}" ]]; then
  SSH_OPTS+=(-i "$DEPLOY_SSH_KEY_PATH")
fi

ssh "${SSH_OPTS[@]}" "${DEPLOY_USER}@${DEPLOY_HOST}" \
  "cd '${DEPLOY_DIR}' && IMAGE_TAG='${TARGET_SHA}' docker compose pull && IMAGE_TAG='${TARGET_SHA}' docker compose up -d"

if [[ -n "${APP_PUBLIC_URL:-}" ]]; then
  echo "==> Verifying health at ${APP_PUBLIC_URL%/}/api/health"
  for i in $(seq 1 12); do
    if curl -fsS "${APP_PUBLIC_URL%/}/api/health" | grep -q '"status":"ok"'; then
      echo "Rollback succeeded and health check passed for SHA ${TARGET_SHA}."
      exit 0
    fi
    sleep 5
  done
  echo "ERROR: Health check failed after rollback to ${TARGET_SHA}." >&2
  exit 1
fi

echo "Rollback command completed for SHA ${TARGET_SHA} (APP_PUBLIC_URL unset; verify health manually)."
