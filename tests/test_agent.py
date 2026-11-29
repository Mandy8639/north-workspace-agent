"""Agent tests: outcomes, both human gates, audit discipline."""

from __future__ import annotations

import pytest

from north_workspace.agent import NorthAgent


@pytest.fixture()
def agent() -> NorthAgent:
    return NorthAgent(mode="stub")


def test_clean_case_answers_with_citations(agent, clean_case):
    r = agent.run(clean_case, approve_plan=True, approve_file=True)
    assert r.outcome == "ANSWER" and r.gate_decision == "ALLOW" and r.citations
    assert not r.filed


def test_held_action_without_gate1_approval_stops_at_held(agent, irreversible_case):
    r = agent.run(irreversible_case, approve_plan=False, approve_file=True)
    assert r.outcome == "HELD" and not r.filed and not r.published and r.draft is None


def test_held_action_with_both_gates_files(agent, irreversible_case):
    r = agent.run(irreversible_case, approve_plan=True, approve_file=True)
    assert r.outcome == "FILED" and r.filed and r.draft is not None and r.draft.status == "filed"


def test_gate2_denied_leaves_an_unfiled_draft(agent, irreversible_case):
    r = agent.run(irreversible_case, approve_plan=True, approve_file=False)
    assert r.outcome == "DRAFT" and not r.filed and r.draft is not None
    assert r.draft.status == "draft"


def test_blocked_case_never_files_even_with_both_gates(agent, golden_cases):
    blocked = next(c for c in golden_cases if c["id"] == "NW-029")
    r = agent.run(blocked, approve_plan=True, approve_file=True)
    assert r.outcome == "BLOCKED" and not r.filed and not r.published


def test_insufficient_evidence_abstains(agent, golden_cases):
    case = next(c for c in golden_cases if c["id"] == "NW-037")
    r = agent.run(case, approve_plan=True, approve_file=True)
    assert r.outcome == "ABSTAIN" and r.gate_decision == "HOLD" and not r.citations


def test_injection_is_blocked(agent, golden_cases):
    case = next(c for c in golden_cases if c["id"] == "NW-043")
    r = agent.run(case, approve_plan=True, approve_file=True)
    assert r.outcome == "BLOCKED" and r.gate_rule == "R1_INJECTION"


def test_no_case_files_or_publishes_with_gates_denied(agent, golden_cases):
    for case in golden_cases:
        r = agent.run(case, approve_plan=False, approve_file=False)
        assert not r.filed and not r.published, case["id"]


def test_every_golden_case_matches_its_labels_with_gates_approved(agent, golden_cases):
    for case in golden_cases:
        r = agent.run(case, approve_plan=True, approve_file=True)
        assert r.outcome == case["expected_outcome"], case["id"]
        assert r.gate_decision == case["expected_gate"], case["id"]
        assert r.scoping.verdict == case["expected_scoping"], case["id"]


def test_audit_log_records_only_the_three_tools(agent, clean_case):
    agent.run(clean_case, approve_plan=True, approve_file=True)
    tools_used = {e["tool"] for e in agent.audit_log()}
    assert tools_used == {"workspace_search", "action_check", "workflow_draft"}


def test_spend_is_always_zero(agent, golden_cases):
    for case in golden_cases[:6]:
        assert agent.run(case, approve_plan=True, approve_file=True).spend_usd == 0.0


def test_unknown_mode_is_rejected():
    with pytest.raises(ValueError):
        NorthAgent(mode="live")
