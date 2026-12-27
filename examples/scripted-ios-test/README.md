# Scripted iOS Test Examples

Zero-dependency Python 3 + Bash examples showing how to automate a **virtual ARM64 iOS** device via the **Phone X MCP Server (`POST /mcp`)** and REST API.

## Quick Run

```bash
export PHONEX_API_URL="https://phonex.cloud"
export PHONEX_TOKEN="px_vm_YOUR_TOKEN"
export PHONEX_VM_ID="vm_demo_01"

./run_demo.sh
```

## Atomic Profile Switch + Smoke Test

Switch from `vm_demo_01` to `vm_demo_02` on the same concurrent seat before running assertions (requires a workspace-level `px_acct_*` token with `vm:control` or a scoped `px_vm_*` token covering both IDs):

```bash
python3 smoke_test.py \
  --api-url "https://phonex.cloud" \
  --token "px_acct_YOUR_TOKEN" \
  --vm-id vm_demo_02 \
  --switch-from vm_demo_01 \
  --bundle-id com.apple.Preferences \
  --check-proxy
```

## Capture Note (REST / SSE)

Live Capture is exposed over REST/SSE (requires `Fleet & API Pass`; full HAR export requires `Security Research Pass`, Early Access):

```bash
curl -sS -X POST "${PHONEX_API_URL}/api/vms/${PHONEX_VM_ID}/capture/session" \
  -H "Authorization: Bearer ${PHONEX_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"auto_proxy":true}'

curl -N -sS "${PHONEX_API_URL}/api/vms/${PHONEX_VM_ID}/capture/stream" \
  -H "Authorization: Bearer ${PHONEX_TOKEN}"
```
