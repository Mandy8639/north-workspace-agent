"""Tool tests: exactly three tools, governed search, draft discipline."""

from __future__ import annotations

from north_workspace.tools import ALLOWED_TOOLS, action_check, workflow_draft, workspace_search
from north_workspace import planner


def test_exactly_three_tools_with_the_required_names():
    assert ALLOWED_TOOLS == ["workspace_search", "action_check", "workflow_draft"]
    assert len(ALLOWED_TOOLS) == 3


def test_search_returns_domain_evidence_for_clean_case(clean_case):
    hits = workspace_search(clean_case)
    assert hits, "clean case must have governed evidence"
    assert all(h.domain == "compliance" for h in hits)


def test_search_never_returns_records_above_requester_clearance():
    case = {
        "request": "What is the sanctions screening policy for a wire payment release?",
        "domain": "payments",
        "requester": {"name": "X", "role": "associate", "clearance": 1},
    }
    hits = workspace_search(case)
    assert all(h.doc_id not in {"POL-05", "TKT-03", "PRD-07"} for h in hits)


def test_search_returns_nothing_for_an_unknown_domain():
    case = {
        "request": "What is our policy for crypto custody of client digital assets?",
        "domain": "crypto",
        "requester": {"name": "X", "role": "analyst", "clearance": 2},
    }
    assert workspace_search(case) == []


def test_search_is_sorted_by_score_then_freshness(clean_case):
    hits = workspace_search(clean_case)
    keys = [(-h.score, h.freshness_days, h.doc_id) for h in hits]
    assert keys == sorted(keys)


def test_action_check_uses_the_gate(clean_case):
    decision = action_check(clean_case, workspace_search(clean_case))
    assert decision.decision == "ALLOW"


def test_workflow_draft_cites_only_search_hits(clean_case):
    hits = workspace_search(clean_case)
    draft = workflow_draft(clean_case, hits, planner.make_plan(clean_case), "ALLOW")
    assert draft.citations == [h.doc_id for h in hits]
    assert draft.status == "draft"
    assert draft.scoping.verdict == "REUSE"
