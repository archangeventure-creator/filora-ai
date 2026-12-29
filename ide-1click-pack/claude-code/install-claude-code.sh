#!/bin/bash
# 1-Click Installer — Filou.dev Remote MCP Server for Claude Code (macOS / Linux)
# Usage:
#   ./install-claude-code.sh                 # Installs in "local" scope using $FILOU_API_KEY (must be set)
#   ./install-claude-code.sh --sandbox       # Installs with the free €0.00 Developer Sandbox key (no card required)
#   ./install-claude-code.sh --scope user    # Installs in "user" scope (local | user | project)
#
# SECURITY: Never expands a live fk_live_... key into a git-tracked "project" .mcp.json.
# Get a prepaid EUR key (from €10, zero subscription) at https://filou.dev/#activer-cle

set -euo pipefail

SCOPE="local"
USE_SANDBOX=0

while [ $# -gt 0 ]; do
  case "$1" in
    --sandbox)
      USE_SANDBOX=1
      shift
      ;;
    --scope)
      SCOPE="${2:-}"
      shift 2
      ;;
    local|user|project)
      SCOPE="$1"
      shift
      ;;
    -h|--help)
      echo "Usage: $0 [--sandbox] [--scope local|user|project]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1 (expected --sandbox or --scope local|user|project)" >&2
      exit 1
      ;;
  esac
done

case "${SCOPE}" in
  local|user|project) ;;
  *)
    echo "Error: Invalid scope '${SCOPE}'. Must be local, user, or project." >&2
    exit 1
    ;;
esac

if ! command -v claude >/dev/null 2>&1; then
  echo "Error: 'claude' CLI not found in PATH. Install Claude Code first." >&2
  exit 1
fi

if [ "${USE_SANDBOX}" -eq 1 ]; then
  AUTH_HEADER='Authorization: Bearer fk_test_filora_sandbox_000000000000000000000000'
  echo "Installing Filou.dev MCP [SANDBOX €0] into Claude Code (scope: ${SCOPE})..."
elif [ "${SCOPE}" = "project" ]; then
  # Keep literal ${FILOU_API_KEY} in project .mcp.json so live secrets are never committed to Git
  AUTH_HEADER='Authorization: Bearer ${FILOU_API_KEY}'
  echo "Installing Filou.dev MCP into project .mcp.json using literal \${FILOU_API_KEY} (export FILOU_API_KEY in your shell)."
else
  if [ -z "${FILOU_API_KEY:-}" ]; then
    echo "Error: FILOU_API_KEY is not set. Export FILOU_API_KEY or rerun with --sandbox to test at €0.00." >&2
    exit 1
  fi
  AUTH_HEADER="Authorization: Bearer ${FILOU_API_KEY}"
  echo "Installing Filou.dev MCP into Claude Code (scope: ${SCOPE})..."
fi

# Note: positional <name> <url> come BEFORE variadic --header flags
claude mcp add \
  --transport http \
  --scope "${SCOPE}" \
  filou \
  https://filou.dev/mcp \
  --header "${AUTH_HEADER}" \
  --header "Accept: application/json, text/event-stream"

echo "Done! Verify with: claude mcp list"
echo 'First test prompt: "List Filou.dev image models and estimate a 16:9 hero visual (do not generate yet)."'
