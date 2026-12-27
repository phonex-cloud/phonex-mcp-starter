#!/usr/bin/env bash
set -euo pipefail

: "${PHONEX_API_URL:=https://phonex.cloud}"
: "${PHONEX_TOKEN:?Set PHONEX_TOKEN=px_vm_YOUR_TOKEN before running this demo}"
: "${PHONEX_VM_ID:=vm_demo_01}"
: "${APP_BUNDLE_ID:=com.apple.Preferences}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=== 1. MCP initialize check (${PHONEX_API_URL}/mcp) ==="
curl -sS -X POST "${PHONEX_API_URL%/}/mcp" \
  -H "Authorization: Bearer ${PHONEX_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' | python3 -m json.tool

echo ""
echo "=== 2. Running scripted iOS smoke test on ${PHONEX_VM_ID} ==="
python3 "${SCRIPT_DIR}/smoke_test.py" \
  --api-url "${PHONEX_API_URL}" \
  --token "${PHONEX_TOKEN}" \
  --vm-id "${PHONEX_VM_ID}" \
  --bundle-id "${APP_BUNDLE_ID}" \
  --check-proxy \
  --tap-first \
  --save-dir "${SCRIPT_DIR}/artifacts"
