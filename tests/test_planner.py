"""Planner tests: fixed Plan-and-Execute plan, grounded ReAct trace."""

from __future__ import annotations

from north_workspace import planner


def test_plan_is_fixed_and_names_both_human_gates(clean_case):
    plan = planner.make_plan(clean_case)
    assert len(plan) == 5
    assert "workspace_search" in plan[0]
    assert "action_check" in plan[1]
    assert "workflow_draft" in plan[2]
    assert "Gate 1" in plan[3] and "Gate 2" in plan[4]


def test_plan_never_invents_extra_tools(clean_case):
    joined = " ".join(planner.make_plan(clean_case))
    for tool in ("workspace_search", "action_check", "workflow_draft"):
        assert joined.count(tool) == 1


def test_react_trace_alternates_thought_action_observation(clean_case):
    trace = planner.react_trace(clean_case, evidence_count=4, gate_decision="ALLOW")
    assert [t["step"] for t in trace] == ["Thought", "Action", "Observation"] * 3
    assert "4 corpus record(s)" in trace[2]["text"]
    assert "ALLOW" in trace[5]["text"]
