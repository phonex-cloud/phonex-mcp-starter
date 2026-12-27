---
name: phonex-ios-testing
description: Scripted iOS QA and automation workflow for Phone X virtual ARM64 iOS instances via the live Streamable HTTP iOS MCP Server (POST /mcp, v1.2.0, 23 tools + 2 read-only resources). Covers explicit VM targeting, control leases (409 lease_changed human preemption), UI-tree-first inspection, settled input loops with frame_hash stuck detection, BYO proxy verification, atomic profile switching, and zero-plaintext Vault credential injection.
---

# Phone X Scripted iOS Testing

Use this skill whenever an AI coding assistant needs to test, inspect, or automate an iOS app running on a **Phone X virtual ARM64 iOS** instance via the live Streamable HTTP MCP Server (`POST /mcp`, v1.2.0).

> **Environment & Access Disclosure**:
> - Phone X runs **virtual ARM64 iOS** environments (handset and tablet profiles) on dedicated **ARM64 silicon** hardware. Independent platform.
> - There is **no physical SIM, eSIM, or cellular baseband**. Only test authorized `.ipa` packages (`BYO authorized .ipa only`).
> - **Permission Gates**: Read-only MCP observation tools are available on Trial / Base plans. External MCP write tools (`vm_start`, `vm_stop`, `vm_input`, `app_launch`, `proxy_bind`, `vault_fill`, `schedule_*`, `auth_mint_vm_token`) require **`Fleet & API Pass` (`+$79/mo`)** plus fine-grained `px_vm_*` token scopes.
> - **Live Capture Boundary**: Real-time split-pane HTTP inspection runs over REST/SSE (`/api/vms/{id}/capture/*`, requires `Fleet & API Pass`) and is not registered as an MCP tool today. `Security Research Pass` (`+$149/mo`) and `Cloud Static Analysis Pool v2` are currently **Early Access**.

---

## Core Rules

1. **Always pass an explicit `vm_id`**: Never assume a global default device. Confirm the target `vm_id` from user instructions, `PHONEX_VM_ID`, or the `phonex://fleet` MCP resource.
2. **Use scoped tokens (`px_vm_*`)**: Prefer least-privilege tokens bound to explicit `allowed_vm_ids[]` and `scopes[]`.
3. **Never ask for plaintext secrets**: When a screen asks for credentials or TOTP codes, use `vault_list_refs` and `vault_fill`. Do **not** type passwords via `vm_input(action="type")`.
4. **Respect human preemption (`409 lease_changed`)**: If a human takes over the live canvas, stop all write calls immediately and wait for handback.

---

## Standard 6-Step Testing Loop

### 1. Optional Pre-Flight: Switch Profile or Check Proxy

- To swap independent profiles on a single concurrent seat (`0.07 MiB` APFS CoW delta observed; `5.02s` API switch / `15.68s` guest ready), call REST `POST /api/vms/{target_vm_id}/start` with `{"switch_from_vm_id": "<old_vm_id>"}` (or MCP `vm_start` with `switch_from_vm_id`). The server validates quota before stopping the old profile.
- If the test requires a specific exit IP or region, run:
  ```json
  proxy_check({ "vm_id": "<vm_id>" })
  ```
  Abort and report `proxy_unreachable` if the proxy probe fails.

### 2. Acquire the Control Lease (`vm_lease`)

Before launching apps or sending inputs:

```json
vm_lease({
  "vm_id": "<vm_id>",
  "action": "acquire",
  "holder_label": "phonex-ios-testing"
})
```

Save `lease_epoch` and renew it during long runs (`action: "renew"`).

### 3. Inspect UI Tree First, Screenshot as Fallback

Read the compact interactive accessibility tree first (low latency, low token cost):

```json
vm_ui_tree({
  "vm_id": "<vm_id>",
  "interactive_only": true,
  "max_nodes": 120,
  "include_text": true
})
```

- Handle any non-empty `blocking_alert` (system permissions, trust prompts, cookie banners) before advancing.
- Prefer targeting elements by `element_ref` (e.g., `"e14"`).

Call `vm_screen` when the UI tree is empty/opaque (WebViews, custom canvases) or when you need visual evidence or coordinates:

```json
vm_screen({
  "vm_id": "<vm_id>",
  "max_width": 720,
  "format": "jpeg",
  "quality": 75,
  "grid_overlay": false
})
```

Record the SHA-256 `frame_hash` from every screenshot.

### 4. Execute Settled Input Actions in One Call

Combine action + settle wait + post-action screenshot inside a single `vm_input` call:

```json
vm_input({
  "vm_id": "<vm_id>",
  "lease_epoch": 1,
  "action": "tap",
  "element_ref": "e14",
  "settle_ms": 800,
  "return_screen": true
})
```

Supported actions: `tap`, `double_tap`, `long_press`, `swipe`, `type`, `key`, `home`, `back`.

### 5. Detect Stuck Frames with `frame_hash`

Compare the returned `frame_hash` against the previous step:

- If `frame_hash` is unchanged **twice in a row**, do **not** repeat the same action blindly.
- Re-read `vm_ui_tree` to check for `blocking_alert`, disabled elements, or focus drift.
- Switch strategy (scroll via `swipe`, fall back to `vm_screen(grid_overlay=true)` + `norm_1000` coordinates, or navigate `back`).
- If still stuck, stop and report `status: "blocked"` with the last two `frame_hash` and `tree_hash` values.

### 6. Release the Lease & Emit Structured Evidence

Unless preempted by `409 lease_changed` (never release a human-held lease), always release on exit:

```json
vm_lease({
  "vm_id": "<vm_id>",
  "action": "release",
  "lease_epoch": 1
})
```

Return a concise JSON summary:

```json
{
  "vm_id": "vm_demo_01",
  "target": "com.apple.Preferences",
  "status": "ok",
  "blocked_reason": null,
  "screens_visited": [
    { "step": "01-landing", "frame_hash": "sha256:..." },
    { "step": "02-after-tap", "frame_hash": "sha256:..." }
  ],
  "alerts_handled": [],
  "anomalies": []
}
```

---

## Stop Conditions & Error Codes

| Code | Retryable | Required Action |
| --- | --- | --- |
| `lease_changed` (HTTP 409) | `false` | Pause all writes immediately and wait for human handback |
| `vm_stopped` | `true` | Call `vm_start(vm_id)` and wait until ready |
| `proxy_unreachable` | `true` | Run `proxy_check(vm_id)`; report or rebind if authorized |
| `addon_required` / `plan_upgrade_required` | `false` | Stop and report the missing entitlement (e.g. `Fleet & API Pass`) |
| `sms_or_email_otp` / `captcha_or_face_verify` / `payment_confirmation` | `false` | Stop and escalate to human operator |
