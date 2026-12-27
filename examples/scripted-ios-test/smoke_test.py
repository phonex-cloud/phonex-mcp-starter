#!/usr/bin/env python3
"""Scripted iOS smoke test demo using the Phone X MCP Server.

Workflow:
1. Initialize MCP session and inspect available tools.
2. Optionally perform an atomic profile switch via REST (switch_from_vm_id).
3. Acquire a control lease (lease_epoch) on the explicit target VM.
4. Optionally verify BYO proxy exit IP and geolocation via proxy_check.
5. Launch target app (default: com.apple.Preferences).
6. Read compact interactive UI tree (vm_ui_tree) and assert elements exist.
7. Capture compact screenshot (vm_screen) and record SHA-256 frame_hash.
8. Optionally tap the first interactive element using vm_input (settle + screenshot)
   and check whether frame_hash changed (basic stuck-frame check).
9. Release the control lease cleanly (unless preempted by 409 lease_changed).
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

from phonex_client import PhoneXClient, PhoneXError


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run a scripted Phone X iOS smoke test.")
    p.add_argument("--api-url", default=os.environ.get("PHONEX_API_URL", "https://phonex.cloud"))
    p.add_argument("--token", default=os.environ.get("PHONEX_TOKEN", ""))
    p.add_argument("--vm-id", default=os.environ.get("PHONEX_VM_ID", "vm_demo_01"))
    p.add_argument("--switch-from", default=None, help="Optional running VM ID to stop atomically before starting --vm-id")
    p.add_argument("--bundle-id", default="com.apple.Preferences", help="Target iOS bundle ID")
    p.add_argument("--check-proxy", action="store_true", help="Verify BYO proxy exit IP and timezone")
    p.add_argument("--tap-first", action="store_true", help="Tap the first enabled element_ref and verify frame_hash change")
    p.add_argument("--save-dir", default="", help="Optional directory to save captured screenshot images")
    return p.parse_args()


def save_images(image_blocks: list[dict[str, Any]], save_dir: Path, prefix: str) -> list[str]:
    saved: list[str] = []
    if not image_blocks:
        return saved
    save_dir.mkdir(parents=True, exist_ok=True)
    for idx, block in enumerate(image_blocks):
        data = block.get("data") or ""
        if not data:
            continue
        mime = block.get("mimeType", "image/jpeg")
        ext = "webp" if "webp" in mime else "jpg"
        out = save_dir / f"{prefix}-{idx}.{ext}"
        out.write_bytes(base64.b64decode(data))
        saved.append(str(out))
    return saved


def _is_retryable_ui_tree_error(exc: PhoneXError) -> bool:
    payload = exc.payload if isinstance(exc.payload, dict) else {}
    code = str(payload.get("code") or "")
    msg = str(exc)
    if code == "lease_changed" or "lease_changed" in msg or exc.status_code == 409 and code != "device_locked":
        return False
    if code in {"device_locked", "ui_not_ready"}:
        return True
    if payload.get("retryable") is True and ("ax" in msg.lower() or "lock" in msg.lower() or "ui" in code):
        return True
    return "-25216" in msg or "-25215" in msg


def read_ui_tree_with_cold_boot_retry(
    client: PhoneXClient,
    vm_id: str,
    bundle_id: str,
    lease_epoch: int,
    max_attempts: int = 3,
    base_backoff_sec: float = 0.8,
) -> tuple[dict[str, Any], int]:
    """Read interactive UI tree, waking/relaunching once if a cold-booted device is locked or AX is warming up."""
    woke_once = False
    last_exc: PhoneXError | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            tree, _ = client.call_tool(
                "vm_ui_tree",
                {"vm_id": vm_id, "interactive_only": True, "max_nodes": 120},
            )
            return tree, attempt
        except PhoneXError as exc:
            if not _is_retryable_ui_tree_error(exc) or attempt >= max_attempts:
                raise
            last_exc = exc
            if not woke_once:
                woke_once = True
                try:
                    client.call_tool(
                        "vm_input",
                        {
                            "vm_id": vm_id,
                            "lease_epoch": lease_epoch,
                            "action": "home",
                            "settle_ms": 800,
                            "return_screen": False,
                        },
                    )
                except PhoneXError as wake_exc:
                    wake_payload = wake_exc.payload if isinstance(wake_exc.payload, dict) else {}
                    if wake_payload.get("code") == "lease_changed" or "lease_changed" in str(wake_exc):
                        raise
                client.call_tool("app_launch", {"vm_id": vm_id, "bundle_id": bundle_id})
            time.sleep(min(3.0, base_backoff_sec * attempt))
    if last_exc is not None:
        raise last_exc
    return {}, max_attempts


def main() -> int:
    args = parse_args()
    if not args.token:
        print("Error: set PHONEX_TOKEN or pass --token px_vm_YOUR_TOKEN", file=sys.stderr)
        return 2

    client = PhoneXClient(args.api_url, args.token)
    save_dir = Path(args.save_dir) if args.save_dir else None

    report: dict[str, Any] = {
        "vm_id": args.vm_id,
        "bundle_id": args.bundle_id,
        "status": "failed",
        "blocked_reason": None,
        "switched_from": None,
        "proxy": None,
        "screens": [],
        "ui_elements": 0,
        "artifacts": [],
    }

    lease_epoch: int | None = None
    preempted = False

    try:
        init_info = client.initialize()
        tools = [t.get("name") for t in client.list_tools()]
        report["server"] = init_info.get("serverInfo")
        report["tool_count"] = len(tools)

        if args.switch_from:
            switch_res = client.start_vm(args.vm_id, switch_from_vm_id=args.switch_from)
            report["switched_from"] = switch_res.get("switched_from")

        lease, _ = client.call_tool(
            "vm_lease",
            {"vm_id": args.vm_id, "action": "acquire", "holder_label": "phonex-mcp-starter"},
        )
        lease_epoch = int(lease.get("lease_epoch", 1))

        if args.check_proxy:
            proxy_res, _ = client.call_tool("proxy_check", {"vm_id": args.vm_id})
            report["proxy"] = proxy_res

        client.call_tool("app_launch", {"vm_id": args.vm_id, "bundle_id": args.bundle_id})

        tree, ui_attempts = read_ui_tree_with_cold_boot_retry(
            client,
            args.vm_id,
            args.bundle_id,
            lease_epoch,
        )
        elements = list(tree.get("elements") or [])
        report["ui_tree_attempts"] = ui_attempts
        report["ui_elements"] = len(elements)
        report["blocking_alert"] = tree.get("blocking_alert")
        if not elements:
            report["status"] = "blocked"
            report["blocked_reason"] = "empty_ui_tree"
            print(json.dumps(report, indent=2))
            return 1

        screen1, imgs1 = client.call_tool(
            "vm_screen",
            {"vm_id": args.vm_id, "max_width": 720, "format": "jpeg", "quality": 75},
        )
        hash1 = screen1.get("frame_hash")
        report["screens"].append({"step": "01-landing", "frame_hash": hash1})
        if save_dir:
            report["artifacts"].extend(save_images(imgs1, save_dir, "01-landing"))

        if args.tap_first:
            target_ref = next(
                (el.get("ref") for el in elements if el.get("ref") and el.get("enabled", True)),
                None,
            )
            if target_ref:
                act, imgs2 = client.call_tool(
                    "vm_input",
                    {
                        "vm_id": args.vm_id,
                        "lease_epoch": lease_epoch,
                        "action": "tap",
                        "element_ref": target_ref,
                        "settle_ms": 800,
                        "return_screen": True,
                    },
                )
                hash2 = act.get("frame_hash")
                report["screens"].append(
                    {
                        "step": "02-after-tap",
                        "element_ref": target_ref,
                        "frame_hash": hash2,
                        "frame_changed": bool(hash1 and hash2 and hash1 != hash2),
                    }
                )
                if save_dir:
                    report["artifacts"].extend(save_images(imgs2, save_dir, "02-after-tap"))

        report["status"] = "ok"
        print(json.dumps(report, indent=2))
        return 0

    except PhoneXError as exc:
        msg = str(exc)
        if "lease_changed" in msg or exc.status_code == 409:
            preempted = True
            report["status"] = "blocked"
            report["blocked_reason"] = "lease_changed"
        else:
            report["status"] = "failed"
            report["error"] = msg
        print(json.dumps(report, indent=2))
        return 1

    finally:
        if lease_epoch is not None and not preempted:
            try:
                client.call_tool(
                    "vm_lease",
                    {"vm_id": args.vm_id, "action": "release", "lease_epoch": lease_epoch},
                )
            except PhoneXError:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
