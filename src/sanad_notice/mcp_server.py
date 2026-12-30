"""Minimal MCP server over stdio (JSON-RPC 2.0), standard library only.

Implements initialize, ping, tools/list and tools/call for one tool:
extract_school_notice. Run: python3 -m sanad_notice.mcp_server
"""
from __future__ import annotations

import json
import sys

from .extractor import extract_notice

TOOL = {
    "name": "extract_school_notice",
    "description": (
        "Extract structured deadlines, times, AED amounts, classes, actions "
        "and items-to-bring from an Arabic or English school notice, redact "
        "detected personal data, and draft Arabic + English parent messages "
        "for teacher approval. Deterministic; no storage; demo data only "
        "until a school approves production use."),
    "inputSchema": {
        "type": "object",
        "properties": {
            "text": {"type": "string",
                     "description": "Full text of one school notice."},
            "reference_date": {
                "type": "string",
                "description": "ISO date (YYYY-MM-DD) resolving today/tomorrow."},
            "locale": {"type": "string", "enum": ["ar", "en"],
                       "default": "ar"},
        },
        "required": ["text"],
    },
}


def handle(msg: dict) -> dict | None:
    method = msg.get("method")
    mid = msg.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "sanad-notice-extractor",
                           "version": "0.1.0"}}}
    if method == "notifications/initialized":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": [TOOL]}}
    if method == "tools/call":
        params = msg.get("params") or {}
        if params.get("name") != TOOL["name"]:
            return {"jsonrpc": "2.0", "id": mid, "error": {
                "code": -32602, "message": "unknown tool"}}
        args = params.get("arguments") or {}
        try:
            result = extract_notice(
                args.get("text", ""),
                reference_date=args.get("reference_date"),
                locale=args.get("locale", "ar"))
        except (ValueError, TypeError) as exc:
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "isError": True,
                "content": [{"type": "text", "text": str(exc)}]}}
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "content": [{"type": "text",
                         "text": json.dumps(result, ensure_ascii=False)}],
            "structuredContent": result}}
    if mid is None:
        return None
    return {"jsonrpc": "2.0", "id": mid, "error": {
        "code": -32601, "message": f"method not found: {method}"}}


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        response = handle(msg)
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
