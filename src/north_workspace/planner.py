"""The planner: Plan-and-Execute structure with a ReAct-style trace.

Plan-and-Execute: the plan is produced up front, in full, before any
tool runs — search, gate check, draft, then the two human gates. The
plan is fixed and allowlisted; the planner cannot invent extra steps
or extra tools.

ReAct: while the plan executes, the agent records a
Thought -> Action -> Observation trace from the *actual* tool results
(search hit count, gate decision), so the dashboard and the audit log
show reasoning grounded in observations, not free-floating text.
"""

from __future__ import annotations

PLAN_TEMPLATE: list[str] = [
    "Search the governed corpus for evidence (workspace_search)",
    "Check the requested action against the deterministic gate (action_check)",
    "Draft the workflow with citations (workflow_draft)",
    "Gate 1: human plan approval — required before any held action executes",
    "Gate 2: human final confirmation — required before the workflow is filed",
]


def make_plan(case: dict) -> list[str]:
    """The full plan, produced before execution (Plan-and-Execute)."""
    return list(PLAN_TEMPLATE)


def react_trace(case: dict, *, evidence_count: int, gate_decision: str) -> list[dict]:
    """Deterministic ReAct trace built from real tool observations."""
    return [
        {
            "step": "Thought",
            "text": f"Request in domain {case['domain']!r} asks for action "
            f"{case['action']['kind']!r}; I need governed evidence first.",
        },
        {"step": "Action", "text": "workspace_search"},
        {
            "step": "Observation",
            "text": f"{evidence_count} corpus record(s) the requester may see.",
        },
        {
            "step": "Thought",
            "text": "Before drafting anything executable, the action must pass the gate.",
        },
        {"step": "Action", "text": "action_check"},
        {"step": "Observation", "text": f"Gate decision: {gate_decision}."},
        {
            "step": "Thought",
            "text": "Draft only from cited evidence; filing waits for both human gates.",
        },
        {"step": "Action", "text": "workflow_draft"},
        {"step": "Observation", "text": "Draft prepared (or withheld) per the gate decision."},
    ]
