# Phone X MCP Starter — iOS MCP Server & Scripted Mobile Testing

Official lightweight companion repository for **Phone X** — a developer-first **iOS MCP Server** and cloud **virtual ARM64 iOS** platform built on dedicated **ARM64 silicon** for **scripted iOS testing**, automated mobile QA, and AI coding agents.

Looking for a practical **Corellium alternative for iOS** without enterprise sales gates, physical USB racks, or fragile manual click-testing? Connect your AI assistant over standard **Streamable HTTP MCP (`POST /mcp`, live today)**, run deterministic UI-tree and screenshot assertions, isolate every agent with scoped `px_vm_*` tokens, and switch clean independent profiles atomically in seconds.

> **Environment Disclosure**: Phone X provides **virtual ARM64 iOS** environments (compact handset, dual-seat, and tablet profiles) running on dedicated ARM64 silicon hosts. There is **no physical SIM, eSIM, or cellular baseband**, and no built-in app marketplace — bring your own authorized `.ipa` packages (`BYO authorized .ipa only`). Independent platform.

---

## Measured Live Benchmarks (Scripted Automation vs. Manual Click-Ops)

All numbers below come from live runs on Phone X production infrastructure — zero synthetic projections:

| Capability | Measured Result | Why It Matters for CI & Agents |
| --- | --- | --- |
| **Streamable HTTP MCP (`POST /mcp`, `v1.2.0`)** | **`23` typed tools + `2` read-only resources** | Drop-in `protocolVersion: 2025-03-26` — zero proprietary SDK lock-in |
| **End-to-End Scripted XCUITest Suite** | **`8/8` passing in `209.15s`** | Deterministic scripted validation instead of brittle manual screen clicking |
| **Multi-Profile Storage (APFS CoW)** | **`0.07 MiB` physical delta** (two 22 GiB profiles) | Store `max(seat_limit * 5, 5)` clean isolated profiles per concurrent seat |
| **Atomic Same-Node Profile Switch** | **`5.02s` API switch** / `15.68s` guest ready | Swap clean environments via `switch_from_vm_id` without reprovisioning |
| **Programmatic 1-Seat CI Smoke Lifecycle** | **`40.23s` boot → tap → power-off (`$0.0417/run`)** | `$2.50/seat·hr` Compute Wallet stops billing immediately on power-off |
| **Multi-Node Control & Clean Rollback** | **`1.89s` 3-node Fleet Sync · `7.45s` APFS rollback** | Replaces ~25-minute physical factory wipes between test runs |

---

## Why Engineers Use Phone X for Scripted iOS Testing

- **Standard Streamable HTTP iOS MCP Server (`POST /mcp`, v1.2.0, `protocolVersion: 2025-03-26`)**: **23 typed MCP tools** plus **2 read-only MCP resources** (`phonex://fleet`, `phonex://vms/{vm_id}/state`) — works directly with Claude Desktop, Cursor, Codex, or any Streamable HTTP MCP client.
- **UI Tree First, Screenshot Fallback**: Read compact interactive accessibility trees (`vm_ui_tree`) with `element_ref` IDs and `blocking_alert` detection before falling back to compact JPEG/WebP screenshots (`vm_screen`) with SHA-256 `frame_hash` stuck detection.
- **Atomic One-Call Input Loop**: Combine `tap` / `swipe` / `type` / `key` / `home` / `back` + `settle_ms` + post-action screenshot inside a single `vm_input` call.
- **Multi-Profile Isolation & Atomic Switching**: Keep up to `max(seat_limit * 5, 5)` independent stored profiles per concurrent seat (APFS CoW clones measured at **`0.07 MiB`** physical delta across two 22 GiB profiles) and swap them atomically via `switch_from_vm_id` (**`5.02s`** API switch / **`15.68s`** guest ready).
- **BYO Proxy + Fail-Closed + GeoIP Alignment**: Bring your own HTTP/HTTPS/SOCKS5 proxy free on every tier with automatic SSRF validation, Fail-Closed egress isolation, exit IP health checks (`proxy_check`), and GPS/timezone alignment (`geo_align: true`). Zero proxy resale.
- **Scoped `px_vm_*` Tokens & Zero-Plaintext Vault**: Issue short-lived tokens locked to explicit `allowed_vm_ids[]` and `scopes[]`. Inject usernames, passwords, and RFC 6238 TOTP codes directly into the guest input channel at the last hop (`vault_fill`) without ever exposing plaintext secrets in your LLM prompt or logs.
- **Human-in-the-Loop Lease Preemption**: Every write acquires a `lease_epoch` via `vm_lease`. When a human operator clicks the live canvas, the agent immediately receives `409 lease_changed` and pauses cleanly until control is handed back.
- **Live Capture (`strict_vm` REST/SSE)**: Real-time per-VM isolated HTTP traffic inspection over `/api/vms/{id}/capture/*` and the split-pane UI (requires `Fleet & API Pass`; full HAR export belongs to `Security Research Pass`, *Early Access*). Note: Live Capture is exposed via REST/SSE rather than MCP tools today.

---

## Real Availability & Honest Boundaries

| Capability | Live Status & Gate |
| --- | --- |
| Virtual ARM64 iOS 26/27 handset & tablet profiles (API template IDs: `ios26-iphone`, `ios26-iphone-research`, `ios27-iphone`, `ios27-ipad`, `ios27-duo`) | **Live Today** |
| Streamable HTTP MCP Server (`POST /mcp`, v1.2.0 — 23 tools + 2 read-only resources) | **Live Today** (read-only observation tools on Trial/Base; external write tools `vm_start`/`vm_stop`/`vm_input`/`app_launch`/`proxy_bind`/`vault_fill`/`schedule_*`/`auth_mint_vm_token` require `Fleet & API Pass` + scoped `px_vm_*` tokens) |
| Multi-profile APFS CoW storage (`5x` seats, min `5`) & atomic `switch_from_vm_id` | **Live Today** |
| BYO HTTP/HTTPS/SOCKS5 proxy + Fail-Closed + GeoIP/timezone sync | **Live Today** (included free on every tier) |
| Scoped `px_vm_*` tokens, `vm_lease` preemption, AES-GCM Vault (`vault_fill`) | **Live Today** |
| Live Capture split-pane & REST/SSE (`/api/vms/{id}/capture/*`, `strict_vm` isolation) | **Live Today** (`Fleet & API Pass`; not registered as an MCP tool today) |
| Cron schedules (`schedule_list`/`upsert`/`delete`) & multi-snapshots | **Live Today** (`2` / `5` / `10` snapshot slots by tier) |
| Security Research Pass (full HAR export, Stealth Dynamic Runtime, Kernel Audit, Zero-Impact Memory Dump, WebView Trace) | **Early Access** (waitlist) |
| Cloud Static Analysis Pool v2 | **Early Access** (waitlist) |
| Physical SIM / eSIM / cellular baseband / physical handset sensors | **Not supported** (use physical test devices for radio/sensor matrices) |

---

## 5-Minute Quickstart

### 1. Start with the `$15 / 3-Day Trial`

Sign up at [phonex.cloud](https://phonex.cloud) and launch your first virtual ARM64 iOS instance with the **`$15 / 3-Day Trial`** (credited 100% toward your first `Base Seat` at **`$79/seat/mo`** — or **`$65/seat/mo`** at 5+ seats — or your first `$50+` `Compute Wallet` top-up at **`$2.50/seat·hr`**, billed per minute only while running and stopped immediately on power-off).

Optional workspace-wide passes:
- **Fleet & API Pass** (*Live Today*): `+$79/mo` (`$63.20/mo` yearly) — unlocks MCP write/control tools, Write REST API, `Phone X Fleet Sync`, Live Capture viewing, and 5 snapshot slots/VM.
- **Security Research Pass** (*Early Access*): `+$149/mo` (`$119.20/mo` yearly) — includes `Fleet & API Pass`, full HAR export, deep dynamic analysis capabilities, and 10 snapshot slots/VM.
- **Ultra Dedicated**: `$2,499/mo` (`$1,999.20/mo` yearly) — dedicated 10–15 seat ARM64 silicon node including `Security Research Pass` + `Fleet & API Pass` + `Static Pro`.

*(Annual billing saves 20%.)*

### 2. Mint a Scoped VM Token

Generate a short-lived `px_vm_*` token locked to your target instance (e.g. `vm_demo_01`) and export your environment variables:

```bash
export PHONEX_API_URL="https://phonex.cloud"
export PHONEX_TOKEN="px_vm_YOUR_TOKEN"
export PHONEX_VM_ID="vm_demo_01"
```

*(Note: verify the active control-plane base URL in your workspace dashboard or [`https://phonex.cloud/docs/en/`](https://phonex.cloud/docs/en/).)*

### 3. Connect Your MCP Client

Copy the config matching your editor or agent from [`examples/mcp-config/`](examples/mcp-config/):

- `claude-desktop.json` — Claude Desktop
- `cursor.json` — Cursor
- `codex.json` — Codex
- `generic-mcp.json` — Any Streamable HTTP MCP client

### 4. Run Your First Scripted iOS Smoke Test

Zero third-party Python dependencies required:

```bash
cd examples/scripted-ios-test
chmod +x run_demo.sh
./run_demo.sh
```

Or invoke the Python client directly:

```bash
python3 examples/scripted-ios-test/smoke_test.py \
  --bundle-id com.apple.Preferences \
  --check-proxy
```

To also benchmark atomic same-node profile switching from `vm_demo_01` to `vm_demo_02`:

```bash
PHONEX_TOKEN="px_acct_YOUR_TOKEN" \
python3 examples/scripted-ios-test/smoke_test.py \
  --vm-id vm_demo_02 \
  --switch-from vm_demo_01 \
  --bundle-id com.apple.Preferences
```

---

## Repository Layout

```text
phonex-mcp-starter/
├── README.md
├── LICENSE
├── .gitignore
├── examples/
│   ├── mcp-config/
│   │   ├── claude-desktop.json
│   │   ├── cursor.json
│   │   ├── codex.json
│   │   └── generic-mcp.json
│   └── scripted-ios-test/
│       ├── README.md
│       ├── phonex_client.py
│       ├── smoke_test.py
│       └── run_demo.sh
└── skills/
    └── phonex-ios-testing/
        └── SKILL.md
```

---

## Agent Skill

Drop [`skills/phonex-ios-testing/SKILL.md`](skills/phonex-ios-testing/SKILL.md) into your AI coding assistant's skills directory to teach it the battle-tested single-device loop:

1. Always pass an explicit `vm_id`.
2. Acquire and release `vm_lease` (`lease_epoch`), pausing immediately on `409 lease_changed`.
3. Prefer `vm_ui_tree` over screenshots; use `vm_screen` as fallback and track `frame_hash`.
4. Send settled actions via `vm_input(settle_ms=800, return_screen=true)`.
5. Never put plaintext passwords or TOTP secrets in prompts — use `vault_fill`.
6. Return structured JSON pass / blocked / fail evidence.

---

## Docs & Companion Tools

- **Full API, MCP & Pricing Docs**: [https://phonex.cloud/docs/en/](https://phonex.cloud/docs/en/)
- **Pre-Flight Static Manifest Inspector (Free, Zero-Upload)**: [PlistCheck (`https://plist.phonex.cloud`)](https://plist.phonex.cloud) — inspect `Info.plist`, `Entitlements`, `embedded.mobileprovision`, `PrivacyInfo.xcprivacy`, and `.ipa` metadata 100% locally in your browser before booting a dynamic test instance.

---

## License

This starter repository (client configs, thin Python/Shell examples, and Agent Skill) is released under the [MIT License](LICENSE). The Phone X cloud platform and virtualization runtime remain closed source.
