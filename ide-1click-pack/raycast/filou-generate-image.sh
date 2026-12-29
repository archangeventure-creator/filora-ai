#!/bin/bash

# Required parameters:
# @raycast.schemaVersion 1
# @raycast.title Generate Image / SVG (Filou.dev)
# @raycast.mode fullOutput

# Optional parameters:
# @raycast.icon 🎨
# @raycast.packageName Filou.dev
# @raycast.argument1 { "type": "text", "placeholder": "Prompt (e.g. Minimalist lighthouse logo)" }
# @raycast.argument2 { "type": "text", "placeholder": "Model (default: nano-banana-3)", "optional": true }
# @raycast.argument3 { "type": "text", "placeholder": "Resolution (2k/4k/8k/vector)", "optional": true }

# Documentation:
# @raycast.description Generate 1K-8K images or editable Vector .SVG logos in EUR via Filou.dev (macOS; reads FILOU_API_KEY or Keychain "filou-api-key", falls back to €0 Sandbox).
# @raycast.author Filora France
# @raycast.authorURL https://filou.dev/#activer-cle

set -euo pipefail

# Raycast runs in a non-login shell: ensure Homebrew & standard macOS binaries are in PATH
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:${PATH:-}"

if ! command -v curl >/dev/null 2>&1; then
  echo "Error: 'curl' not found in PATH."
  exit 1
fi

PYTHON_BIN=""
if command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"
else
  echo "Error: 'python3' not found in PATH."
  exit 1
fi

PROMPT="${1:-}"
MODEL="${2:-nano-banana-3}"
RESOLUTION="${3:-2k}"
ASPECT_RATIO="${FILOU_ASPECT_RATIO:-16:9}"
MAX_COST_CENTS="${FILOU_MAX_COST_CENTS:-25}"

if [ -z "${PROMPT}" ]; then
  echo "Error: Prompt is required."
  exit 1
fi

# Bash 3.2 compatible positive-integer check
case "${MAX_COST_CENTS}" in
  ''|*[!0-9]*|0)
    echo "Error: FILOU_MAX_COST_CENTS must be a positive integer (EUR cents), got '${MAX_COST_CENTS}'."
    exit 1
    ;;
esac

case "${ASPECT_RATIO}" in
  16:9|9:16|1:1|4:3|3:4|3:2|2:3|21:9) ;;
  *)
    echo "Error: Unsupported FILOU_ASPECT_RATIO '${ASPECT_RATIO}'. Allowed: 16:9, 9:16, 1:1, 4:3, 3:4, 3:2, 2:3, 21:9."
    exit 1
    ;;
esac

if [ "${MODEL}" = "recraft-v4.1-vector" ]; then
  RESOLUTION="vector"
fi

# Resolve key: 1) FILOU_API_KEY env, 2) macOS Keychain ("filou-api-key"), 3) free €0 Sandbox
API_KEY="${FILOU_API_KEY:-}"
if [ -z "${API_KEY}" ] && command -v security >/dev/null 2>&1; then
  API_KEY=$(security find-generic-password -a "${USER:-}" -s "filou-api-key" -w 2>/dev/null || true)
fi
if [ -z "${API_KEY}" ]; then
  API_KEY="fk_test_filora_sandbox_000000000000000000000000"
fi

# Allow caller to pass FILOU_IDEMPOTENCY_KEY to retry safely after a network timeout
if [ -n "${FILOU_IDEMPOTENCY_KEY:-}" ]; then
  IDEM_KEY="${FILOU_IDEMPOTENCY_KEY}"
elif command -v uuidgen >/dev/null 2>&1; then
  IDEM_KEY="raycast-img-$(uuidgen)"
else
  IDEM_KEY="raycast-img-$("${PYTHON_BIN}" -c 'import uuid; print(uuid.uuid4())')"
fi

PAYLOAD=$("${PYTHON_BIN}" -c '
import json, sys
print(json.dumps({
    "model": sys.argv[1],
    "prompt": sys.argv[2],
    "resolution": sys.argv[3],
    "aspect_ratio": sys.argv[4],
    "max_cost_cents": int(sys.argv[5]),
}))
' "${MODEL}" "${PROMPT}" "${RESOLUTION}" "${ASPECT_RATIO}" "${MAX_COST_CENTS}")

TMP_BODY=$(mktemp)
TMP_URL=$(mktemp)
trap 'rm -f "${TMP_BODY}" "${TMP_URL}"' EXIT

CURL_RC=0
HTTP_CODE=$(curl -sS --connect-timeout 10 --max-time 120 -o "${TMP_BODY}" -w "%{http_code}" \
  -X POST "https://filou.dev/v1/images/generations" \
  -H "Authorization: Bearer ${API_KEY}" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json" \
  -H "Idempotency-Key: ${IDEM_KEY}" \
  -H "User-Agent: Raycast-Filou/1.1.0 (+https://filou.dev)" \
  -d "${PAYLOAD}") || CURL_RC=$?

if [ "${CURL_RC}" -ne 0 ]; then
  echo "Network/Timeout Error (curl exit ${CURL_RC})."
  echo "To retry safely without double-billing, set: FILOU_IDEMPOTENCY_KEY=${IDEM_KEY}"
  exit 1
fi

if [ "${HTTP_CODE}" = "402" ]; then
  echo "HTTP 402 — Insufficient prepaid EUR balance. Top up from €10 at https://filou.dev/#activer-cle"
  cat "${TMP_BODY}"
  exit 1
elif [ "${HTTP_CODE}" = "409" ]; then
  echo "HTTP 409 — Budget guard triggered (max_cost_cents=${MAX_COST_CENTS}, €0.00 debited)."
  cat "${TMP_BODY}"
  exit 1
elif [ "${HTTP_CODE}" -lt 200 ] || [ "${HTTP_CODE}" -ge 300 ]; then
  echo "Filou.dev API Error (HTTP ${HTTP_CODE}) — Idempotency-Key: ${IDEM_KEY}"
  cat "${TMP_BODY}"
  exit 1
fi

"${PYTHON_BIN}" -c '
import json, sys
try:
    with open(sys.argv[1], encoding="utf-8") as fh:
        d = json.load(fh)
except Exception as exc:
    print(f"Invalid JSON response: {exc}")
    sys.exit(1)
url = (d.get("data") or [{}])[0].get("url", "")
mode = "SANDBOX €0" if d.get("sandbox") else "LIVE EUR"
cost_raw = d.get("cost_cents")
bal_raw = d.get("remaining_balance_cents")
cost = f"€{cost_raw / 100.0:.2f}" if cost_raw is not None else "n/a"
bal = f"€{bal_raw / 100.0:.2f}" if bal_raw is not None else "n/a"
model = d.get("model", "")
res = d.get("resolution", "")
job_id = d.get("job_id", "")
print(f"[{mode}] Model: {model} ({res})")
print(f"Job ID: {job_id}")
print(f"Cost: {cost} | Remaining Balance: {bal}")
print(f"URL: {url}")
with open(sys.argv[2], "w", encoding="utf-8") as out:
    out.write(url)
' "${TMP_BODY}" "${TMP_URL}"

FINAL_URL=$(cat "${TMP_URL}")
if [ -n "${FINAL_URL}" ] && command -v pbcopy >/dev/null 2>&1; then
  printf "%s" "${FINAL_URL}" | pbcopy
  echo "(Copied asset URL to macOS clipboard)"
fi
