#!/bin/bash

# Required parameters:
# @raycast.schemaVersion 1
# @raycast.title Check Filou.dev EUR Balance
# @raycast.mode inline
# @raycast.refreshTime 1h

# Optional parameters:
# @raycast.icon 💶
# @raycast.packageName Filou.dev

# Documentation:
# @raycast.description Displays remaining prepaid EUR balance and capacity from GET https://filou.dev/v1/balance (macOS Keychain or FILOU_API_KEY; free €0 Sandbox fallback).
# @raycast.author Filora France
# @raycast.authorURL https://filou.dev/#activer-cle

set -euo pipefail

# Raycast runs in a non-login shell: ensure Homebrew & standard macOS binaries are in PATH
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:${PATH:-}"

if ! command -v curl >/dev/null 2>&1; then
  echo "Filou.dev Error: curl not found"
  exit 1
fi

PYTHON_BIN=""
if command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"
else
  echo "Filou.dev Error: python3 not found"
  exit 1
fi

# Resolve key: 1) FILOU_API_KEY env, 2) macOS Keychain ("filou-api-key"), 3) free €0 Sandbox
API_KEY="${FILOU_API_KEY:-}"
if [ -z "${API_KEY}" ] && command -v security >/dev/null 2>&1; then
  API_KEY=$(security find-generic-password -a "${USER:-}" -s "filou-api-key" -w 2>/dev/null || true)
fi
if [ -z "${API_KEY}" ]; then
  API_KEY="fk_test_filora_sandbox_000000000000000000000000"
fi

TMP_BODY=$(mktemp)
trap 'rm -f "${TMP_BODY}"' EXIT

CURL_RC=0
HTTP_CODE=$(curl -sS --connect-timeout 10 --max-time 30 -o "${TMP_BODY}" -w "%{http_code}" \
  -X GET "https://filou.dev/v1/balance" \
  -H "Authorization: Bearer ${API_KEY}" \
  -H "Accept: application/json" \
  -H "User-Agent: Raycast-Filou/1.1.0 (+https://filou.dev)") || CURL_RC=$?

if [ "${CURL_RC}" -ne 0 ]; then
  echo "Filou.dev Network Error (curl exit ${CURL_RC})"
  exit 1
fi

if [ "${HTTP_CODE}" != "200" ]; then
  echo "Filou.dev Balance Error (HTTP ${HTTP_CODE})"
  exit 1
fi

"${PYTHON_BIN}" -c '
import json, sys
try:
    with open(sys.argv[1], encoding="utf-8") as fh:
        d = json.load(fh)
except Exception as exc:
    print(f"Filou.dev Invalid JSON: {exc}")
    sys.exit(1)
tag = "SANDBOX €0" if d.get("sandbox") else "LIVE"
bal = float(d.get("balance_eur") if d.get("balance_eur") is not None else 0)
cap = d.get("remaining_capacity") or {}
nb3 = cap.get("v1_images_nano_banana_3_2k", "?")
omni = cap.get("v1_videos_omni_1080p_5s", "?")
rst = cap.get("standalone_restorations_2k", "?")
print(f"€{bal:.2f} [{tag}] · {nb3}x NB3 2K · {omni}x Omni 1080p · {rst}x Restore 2K")
' "${TMP_BODY}"
