"""MCP server tests: protocol surface exposes exactly three tools."""

from __future__ import annotations

import json

import pytest

from north_workspace.mcp_server import call_tool, handle


def rpc(method, params=None, rid=1):
    req = {"jsonrpc": "2.0", "id": rid, "method": method}
    if params is not None:
        req["params"] = params
    return handle(req)


def test_initialize_names_the_server():
    resp = rpc("initialize")
    assert resp["result"]["serverInfo"]["name"] == "north-workspace-agent"


def test_tools_list_shows_exactly_three_tools():
    resp = rpc("tools/list")
    names = [t["name"] for t in resp["result"]["tools"]]
    assert names == ["workspace_search", "action_check", "workflow_draft"]


def test_tools_call_search_returns_hits(clean_case):
    resp = rpc("tools/call", {"name": "workspace_search", "arguments": {"case": clean_case}})
    payload = json.loads(resp["result"]["content"][0]["text"])
    assert payload["hits"] and payload["hits"][0]["domain"] == "compliance"


def test_tools_call_action_check_returns_gate_decision(clean_case):
    result = call_tool("action_check", {"case": clean_case})
    assert result["decision"] == "ALLOW" and result["rule"] == "R7_ALLOW"


def test_tools_call_workflow_draft_returns_a_draft(clean_case):
    result = call_tool("workflow_draft", {"case": clean_case})
    assert result["status"] == "draft" and result["citations"]


def test_unlisted_tool_is_rejected(clean_case):
    with pytest.raises(ValueError):
        call_tool("delete_everything", {"case": clean_case})


def test_unknown_method_returns_a_protocol_error():
    resp = rpc("resources/list")
    assert resp["error"]["code"] == -32601
