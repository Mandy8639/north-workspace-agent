"""Minimal MCP server (stdio JSON-RPC 2.0), no external dependencies.

Exposes exactly the three allowlisted tools over the Model Context
Protocol: tools/list and tools/call.
Run: python -m north_workspace.mcp_server
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, is_dataclass

from north_workspace.tools import ALLOWED_TOOLS, action_check, workflow_draft, workspace_search
from north_workspace import planner

TOOLS = {
    "workspace_search": {
        "description": "Governed search over the synthetic Meridian Bank corpus: "
        "permission-filtered by requester clearance, freshest first.",
        "inputSchema": {
            "type": "object",
            "properties": {"case": {"type": "object"}},
            "required": ["case"],
        },
    },
    "action_check": {
        "description": "Deterministic allow/hold/block gate for the requested action. "
        "Checks only; changes nothing, files nothing. No model in the decision path.",
        "inputSchema": {
            "type": "object",
            "properties": {"case": {"type": "object"}},
            "required": ["case"],
        },
    },
    "workflow_draft": {
        "description": "Draft a workflow from cited search evidence, with the reuse/extend/build "
        "scoping verdict. Draft only; filing happens behind human gate 2.",
        "inputSchema": {
            "type": "object",
            "properties": {"case": {"type": "object"}},
            "required": ["case"],
        },
    },
}


def _default(value: object) -> object:
    if is_dataclass(value):
        return asdict(value)  # type: ignore[arg-type]
    return str(value)


def call_tool(name: str, arguments: dict) -> dict:
    if name not in TOOLS:
        raise ValueError(f"tool not allowlisted: {name!r}")
    case = arguments["case"]
    if name == "workspace_search":
        return {"hits": [asdict(h) for h in workspace_search(case)]}
    if name == "action_check":
        hits = workspace_search(case)
        return asdict(action_check(case, hits))
    hits = workspace_search(case)
    decision = action_check(case, hits)
    draft = workflow_draft(case, hits, planner.make_plan(case), decision.decision)
    return json.loads(json.dumps(asdict(draft), default=_default))


def handle(request: dict) -> dict | None:
    method = request.get("method", "")
    rid = request.get("id")
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": rid,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "north-workspace-agent", "version": "0.1.0"},
                "capabilities": {"tools": {}},
            },
        }
    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": rid,
            "result": {"tools": [{"name": n, **TOOLS[n]} for n in ALLOWED_TOOLS]},
        }
    if method == "tools/call":
        params = request.get("params", {})
        try:
            result = call_tool(params.get("name", ""), params.get("arguments", {}))
            return {
                "jsonrpc": "2.0",
                "id": rid,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(result, default=_default)}]
                },
            }
        except Exception as exc:  # noqa: BLE001 - protocol error surface
            return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": str(exc)}}
    if method.startswith("notifications/"):
        return None
    return {
        "jsonrpc": "2.0",
        "id": rid,
        "error": {"code": -32601, "message": f"unknown method: {method}"},
    }


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        response = handle(json.loads(line))
        if response is not None:
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
