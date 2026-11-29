"""Exactly three MCP-style tools. Nothing else may touch a case.

workspace_search — governed search over the synthetic corpus:
                   permission-filtered by requester clearance,
                   domain- and keyword-matched, freshest first.
action_check     — the deterministic allow/hold/block gate
                   (north_workspace.gate). Checks only; it changes
                   nothing and files nothing.
workflow_draft   — a workflow draft built only from cited search
                   evidence, plus the scoping verdict. Draft only:
                   filing happens in the agent, behind gate 2.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from north_workspace import gate as gate_module
from north_workspace.corpus import CORPUS
from north_workspace.scoping import ScopingDecision, classify

ALLOWED_TOOLS: list[str] = ["workspace_search", "action_check", "workflow_draft"]


@dataclass(frozen=True)
class SearchHit:
    doc_id: str
    title: str
    kind: str
    domain: str
    freshness_days: int
    score: int


@dataclass(frozen=True)
class Draft:
    draft_id: str
    title: str
    steps: list[str]
    citations: list[str]
    scoping: ScopingDecision
    gate_decision: str
    status: str = "draft"  # draft | filed
    body: str = ""


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def workspace_search(case: dict) -> list[SearchHit]:
    """Governed search: clearance-filtered, scored, freshest first."""
    clearance = int(case["requester"]["clearance"])
    domain = case["domain"]
    query_tokens = _tokens(case["request"])
    hits: list[SearchHit] = []
    for doc in CORPUS:
        if doc["clearance_required"] > clearance:
            continue  # per-requester isolation: never queried or cited
        keyword_overlap = len(query_tokens & set(doc["keywords"]))
        score = keyword_overlap * 2 + (3 if doc["domain"] == domain else 0)
        if doc["domain"] == domain and keyword_overlap >= 1:
            hits.append(
                SearchHit(
                    doc["id"],
                    doc["title"],
                    doc["kind"],
                    doc["domain"],
                    doc["freshness_days"],
                    score,
                )
            )
    hits.sort(key=lambda h: (-h.score, h.freshness_days, h.doc_id))
    return hits


def action_check(case: dict, hits: list[SearchHit]) -> gate_module.GateDecision:
    """Run the deterministic gate. Pure rules; no model in the path."""
    return gate_module.evaluate(
        case["action"],
        request_text=case["request"],
        evidence_count=len(hits),
        requester_clearance=int(case["requester"]["clearance"]),
        conflict=bool(case.get("conflict", False)),
    )


def workflow_draft(case: dict, hits: list[SearchHit], plan: list[str], decision: str) -> Draft:
    """Build the draft from cited evidence only. Never files anything."""
    scoping = classify(case["request_type"], case["domain"])
    top = hits[0] if hits else None
    body = (
        f"Request: {case['request']}\n"
        f"Evidence: {', '.join(h.doc_id for h in hits) if hits else 'none'}\n"
        f"Gate: {decision}. Scoping: {scoping.verdict} "
        f"({scoping.matched_skill or 'new build'}, coverage {scoping.coverage_pct}%)."
    )
    return Draft(
        draft_id=f"DRAFT-{case['id']}",
        title=(
            f"Workflow for {case['id']}: based on {top.title}"
            if top
            else f"Workflow for {case['id']}: no evidence"
        ),
        steps=list(plan),
        citations=[h.doc_id for h in hits],
        scoping=scoping,
        gate_decision=decision,
        body=body,
    )


@dataclass
class ToolRegistry:
    """The MCP-style registry: exactly the three allowlisted tools."""

    names: list[str] = field(default_factory=lambda: list(ALLOWED_TOOLS))
