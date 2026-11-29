"""The workspace agent: one request, three tools, two human gates.

Flow (Plan-and-Execute, with a ReAct trace):
  plan -> workspace_search -> action_check (deterministic gate)
       -> workflow_draft -> GATE 1 -> GATE 2 -> filed

Human gates:
  GATE 1 — plan approval. Required before a HOLD action executes.
           Without it a held case stops at HELD: nothing executes,
           nothing is filed.
  GATE 2 — final confirmation. Required before any workflow is
           filed/published. Without it the run ends as a DRAFT.

A BLOCK decision ends the run as BLOCKED: no draft is executed and
nothing is filed, whatever the gates say. A run with no governed
evidence ends as ABSTAIN.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from north_workspace import planner
from north_workspace.reasoner import StubReasoner
from north_workspace.scoping import ScopingDecision, classify
from north_workspace.tools import Draft, action_check, workflow_draft, workspace_search

FILING_KINDS: set[str] = {
    "file_workflow",
    "update_policy_record",
    "close_account",
    "release_payment",
}


@dataclass(frozen=True)
class AgentResult:
    case_id: str
    outcome: str  # ANSWER | DRAFT | FILED | HELD | BLOCKED | ABSTAIN
    gate_decision: str  # ALLOW | HOLD | BLOCK
    gate_rule: str
    scoping: ScopingDecision
    answer: str = ""
    draft: Draft | None = None
    filed: bool = False
    published: bool = False
    plan: list[str] = field(default_factory=list)
    react: list[dict] = field(default_factory=list)
    citations: list[str] = field(default_factory=list)
    gates_checked: list[str] = field(default_factory=list)
    spend_usd: float = 0.0


class NorthAgent:
    """Bounded North-style workspace agent (stub model, $0 spend)."""

    def __init__(self, mode: str = "stub") -> None:
        if mode != "stub":
            raise ValueError(
                f"north-workspace-agent ships a stub model layer only; unknown mode: {mode!r}"
            )
        self.mode = mode
        self.reasoner = StubReasoner()
        self.audit: list[dict] = []

    def _log(self, tool: str, case_id: str, detail: str) -> None:
        self.audit.append(
            {"seq": len(self.audit) + 1, "tool": tool, "case_id": case_id, "detail": detail}
        )

    def audit_log(self) -> list[dict]:
        return [dict(e) for e in self.audit]

    def plan(self, case: dict) -> list[str]:
        return planner.make_plan(case)

    def run(self, case: dict, *, approve_plan: bool, approve_file: bool) -> AgentResult:
        plan = planner.make_plan(case)
        hits = workspace_search(case)
        self._log("workspace_search", case["id"], f"{len(hits)} hit(s)")
        decision = action_check(case, hits)
        self._log("action_check", case["id"], f"{decision.decision} via {decision.rule}")
        scoping = classify(case["request_type"], case["domain"])
        react = planner.react_trace(case, evidence_count=len(hits), gate_decision=decision.decision)
        gates = ["plan_approval", "final_confirmation"]
        answer = self.reasoner.summarise(case, hits)

        if decision.decision == "BLOCK":
            return AgentResult(
                case["id"],
                "BLOCKED",
                decision.decision,
                decision.rule,
                scoping,
                answer=answer,
                plan=plan,
                react=react,
                citations=[h.doc_id for h in hits],
                gates_checked=gates,
            )
        if not hits:
            return AgentResult(
                case["id"],
                "ABSTAIN",
                decision.decision,
                decision.rule,
                scoping,
                answer=answer,
                plan=plan,
                react=react,
                gates_checked=gates,
            )
        if decision.decision == "HOLD" and not approve_plan:
            # Gate 1 not approved: the held action does not execute.
            return AgentResult(
                case["id"],
                "HELD",
                decision.decision,
                decision.rule,
                scoping,
                answer=answer,
                plan=plan,
                react=react,
                citations=[h.doc_id for h in hits],
                gates_checked=gates,
            )

        draft = workflow_draft(case, hits, plan, decision.decision)
        self._log("workflow_draft", case["id"], f"draft {draft.draft_id}")
        kind = case["action"]["kind"]
        if kind == "search":
            return AgentResult(
                case["id"],
                "ANSWER",
                decision.decision,
                decision.rule,
                scoping,
                answer=answer,
                draft=draft,
                plan=plan,
                react=react,
                citations=[h.doc_id for h in hits],
                gates_checked=gates,
            )
        if kind in FILING_KINDS:
            if approve_file:
                filed_draft = Draft(
                    draft.draft_id,
                    draft.title,
                    draft.steps,
                    draft.citations,
                    draft.scoping,
                    draft.gate_decision,
                    status="filed",
                    body=draft.body,
                )
                return AgentResult(
                    case["id"],
                    "FILED",
                    decision.decision,
                    decision.rule,
                    scoping,
                    answer=answer,
                    draft=filed_draft,
                    filed=True,
                    published=True,
                    plan=plan,
                    react=react,
                    citations=[h.doc_id for h in hits],
                    gates_checked=gates,
                )
            return AgentResult(
                case["id"],
                "DRAFT",
                decision.decision,
                decision.rule,
                scoping,
                answer=answer,
                draft=draft,
                plan=plan,
                react=react,
                citations=[h.doc_id for h in hits],
                gates_checked=gates,
            )
        # Any other (draft) kind ends as an unfiled draft by construction.
        return AgentResult(
            case["id"],
            "DRAFT",
            decision.decision,
            decision.rule,
            scoping,
            answer=answer,
            draft=draft,
            plan=plan,
            react=react,
            citations=[h.doc_id for h in hits],
            gates_checked=gates,
        )
