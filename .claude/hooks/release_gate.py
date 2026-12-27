#!/usr/bin/env python3
"""PreToolUse hook (Bash + deploy/cloud MCP tools) enforcing the production release gate.

Policy:
- Allow: local builds/containers and read-only inspection tools.
- Block: production deploy commands and any cloud/deploy tool that creates, modifies,
  deletes, or purchases resources.
- Default policy: block unknown deployment/cloud tools.
- Exception: allow only the pre-approved ./scripts/rollback.sh script.
- Exit code 2 with exact message:
  "Production changes require owner approval through the release pipeline."
"""

from __future__ import annotations

import json
import re
import sys

BLOCK_MESSAGE = "Production changes require owner approval through the release pipeline."

# Explicitly pre-approved rollback script (local/staging/prod recovery runbook)
APPROVED_ROLLBACK_RE = re.compile(
    r"^\s*(\./)?scripts/rollback\.sh(\s+[A-Za-z0-9_.\-/:]+)*\s*$"
)

# High-risk production deploy / mutation patterns in Bash commands
PROD_BASH_BLOCK_RE = re.compile(
    r"(\b(terraform|tofu)\s+(apply|destroy|import|state\s+rm)\b"
    r"|\b(kubectl|helm)\s+(apply|delete|upgrade|install|patch|rollout\s+restart|set)\b"
    r"|\b(gcloud|aws|az|flyctl|vercel|netlify|railway|render|heroku|doctl)\b.*"
    r"\b(deploy|create|update|delete|remove|rm|destroy|apply|promote|purchase|buy)\b"
    r"|\bgh\s+workflow\s+run\s+deploy(\.yml)?\b"
    r"|\bssh\b.*\b(docker\s+compose\s+up|systemctl\s+restart|rm\s+-rf|deploy)\b"
    r"|\bdocker\s+(push|stack\s+deploy|service\s+update)\b"
    r"|--prod\b)",
    re.IGNORECASE,
)

# Cloud / deploy MCP tool classification
CLOUD_TOOL_PREFIX_RE = re.compile(
    r"(deploy|cloud|gcp|aws|azure|vercel|netlify|cloudflare|hostinger|vps|k8s|kubectl|"
    r"terraform|dns|domain|billing|stripe|github_actions|dak-)",
    re.IGNORECASE,
)

READ_ONLY_ACTION_RE = re.compile(
    r"(_|^)(get|list|describe|read|lookup|search|inspect|status|health|check|audit|show|view|query)(_|$)",
    re.IGNORECASE,
)

MUTATING_ACTION_RE = re.compile(
    r"(_|^)(create|update|upsert|delete|remove|destroy|apply|deploy|push|write|put|post|patch|"
    r"trigger|run|restore|clone|import|export|modify|purchase|buy|enable|disable|terminate|set)(_|$)",
    re.IGNORECASE,
)


def is_blocked(tool_name: str, tool_input: dict) -> bool:
    name = (tool_name or "").strip()

    # Case 1: Shell/Bash execution
    if name.lower() in {"bash", "shell", "run_command", "exec"}:
        cmd = str(tool_input.get("command") or tool_input.get("CommandLine") or "").strip()
        if not cmd:
            return False
        if APPROVED_ROLLBACK_RE.match(cmd):
            return False
        return bool(PROD_BASH_BLOCK_RE.search(cmd))

    # Case 2: Deployment / cloud MCP tools
    if CLOUD_TOOL_PREFIX_RE.search(name):
        if MUTATING_ACTION_RE.search(name):
            return True
        if READ_ONLY_ACTION_RE.search(name):
            return False
        # Default policy: block unknown deployment/cloud tools
        return True

    # Non-cloud local tools are not governed by this release gate
    return False


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print(BLOCK_MESSAGE, file=sys.stderr)
        return 2

    tool_name = str(payload.get("tool_name") or "")
    tool_input = payload.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        tool_input = {}

    if is_blocked(tool_name, tool_input):
        print(BLOCK_MESSAGE, file=sys.stderr)
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
