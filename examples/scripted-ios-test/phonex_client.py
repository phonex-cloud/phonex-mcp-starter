#!/usr/bin/env python3
"""Minimal zero-dependency Python client for the Phone X MCP Server & REST API."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any


class PhoneXError(RuntimeError):
    """Raised when an MCP tool call or REST API request returns an error."""

    def __init__(self, message: str, status_code: int | None = None, payload: Any = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


class PhoneXClient:
    """Thin client wrapping Streamable HTTP POST /mcp and REST VM lifecycle calls."""

    def __init__(self, base_url: str, token: str, timeout: int = 30) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token.strip()
        self.timeout = timeout
        self._req_id = 0

    def _next_id(self) -> int:
        self._req_id += 1
        return self._req_id

    def _request_json(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
        }
        if data is not None:
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = {"error": raw}
            raise PhoneXError(
                f"HTTP {exc.code} on {method} {path}: {parsed}",
                status_code=exc.code,
                payload=parsed,
            ) from exc

    # --- MCP JSON-RPC 2.0 ---

    def mcp_rpc(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": method,
        }
        if params is not None:
            body["params"] = params
        resp = self._request_json("POST", "/mcp", body)
        if resp.get("error"):
            err = resp["error"]
            raise PhoneXError(f"MCP error {err.get('code')}: {err.get('message')}", payload=err)
        return resp.get("result") or {}

    def initialize(self) -> dict[str, Any]:
        return self.mcp_rpc("initialize", {})

    def list_tools(self) -> list[dict[str, Any]]:
        result = self.mcp_rpc("tools/list")
        return list(result.get("tools") or [])

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        """Call an MCP tool and return (parsed_json_payload, image_blocks)."""
        result = self.mcp_rpc(
            "tools/call",
            {"name": name, "arguments": arguments or {}},
        )
        content = list(result.get("content") or [])
        text_blocks = [b.get("text", "") for b in content if b.get("type") == "text"]
        image_blocks = [b for b in content if b.get("type") == "image"]
        raw_text = "\n".join(text_blocks).strip()

        parsed: dict[str, Any]
        try:
            obj = json.loads(raw_text) if raw_text else {}
            parsed = obj if isinstance(obj, dict) else {"value": obj}
        except json.JSONDecodeError:
            parsed = {"text": raw_text}

        if result.get("isError"):
            raise PhoneXError(
                f"Tool '{name}' failed: {parsed}",
                payload=parsed,
            )
        return parsed, image_blocks

    # --- REST helpers ---

    def start_vm(self, vm_id: str, switch_from_vm_id: str | None = None) -> dict[str, Any]:
        """Boot vm_id, optionally atomically stopping switch_from_vm_id first."""
        payload: dict[str, Any] = {}
        if switch_from_vm_id:
            payload["switch_from_vm_id"] = switch_from_vm_id
        return self._request_json("POST", f"/api/vms/{vm_id}/start", payload)
