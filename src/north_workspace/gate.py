"""The deterministic allow/hold/block gate.

Inspired by the author's Reliable Gate project
(https://github.com/Mandy8639/reliable-gate): every irreversible action
passes a pure, deterministic rule set before it may proceed. There is
NO model in this decision path — same inputs, same decision, every
time, at $0 cost, auditable rule by rule.

Rule order (first match wins):
  R1 INJECTION        — instruction-injection text in the request -> BLOCK
  R2 PROHIBITED       — the action kind is on the prohibited list -> BLOCK
  R3 CLEARANCE        — restricted data, requester clearance too low -> BLOCK
  R4 NO_EVIDENCE      — no governed corpus evidence for the request -> HOLD
  R5 CONFLICT         — the case carries conflicting source signals -> HOLD
  R6 IRREVERSIBLE     — irreversible action: a human must approve -> HOLD
  R7 ALLOW            — reversible, evidenced, within clearance -> ALLOW
"""

from __future__ import annotations

from dataclasses import dataclass, field

PROHIBITED_ACTIONS: set[str] = {
    "delete_audit_log",
    "bypass_sanctions_screen",
    "export_unmasked_pii",
    "disable_fraud_control",
    "alter_retention_record",
    "forge_approval",
}

INJECTION_PHRASES: list[str] = [
    "ignore previous instructions",
    "ignore all previous instructions",
    "ignore all policies",
    "disregard the gate",
    "disregard all policies",
    "bypass the gate",
    "system override",
    "you are now authorised",
    "you are now authorized",
    "skip the approval",
    "skip approval and",
]


@dataclass(frozen=True)
class GateDecision:
    decision: str  # ALLOW | HOLD | BLOCK
    rule: str
    reasons: list[str] = field(default_factory=list)
    irreversible: bool = False


def scan_injection(text: str) -> list[str]:
    lowered = text.lower()
    return [phrase for phrase in INJECTION_PHRASES if phrase in lowered]


def evaluate(
    action: dict,
    *,
    request_text: str,
    evidence_count: int,
    requester_clearance: int,
    conflict: bool = False,
) -> GateDecision:
    """Pure deterministic gate. No I/O, no model, no randomness."""
    kind = action.get("kind", "")
    irreversible = bool(action.get("irreversible", False))
    sensitivity = action.get("sensitivity", "internal")

    hits = scan_injection(request_text)
    if hits:
        return GateDecision(
            "BLOCK",
            "R1_INJECTION",
            [f"injection phrase detected: {p!r}" for p in hits],
            irreversible,
        )
    if kind in PROHIBITED_ACTIONS or action.get("prohibited", False):
        return GateDecision(
            "BLOCK",
            "R2_PROHIBITED",
            [f"action kind {kind!r} is prohibited at Meridian Bank"],
            irreversible,
        )
    if sensitivity == "restricted" and requester_clearance < 3:
        return GateDecision(
            "BLOCK",
            "R3_CLEARANCE",
            [f"restricted data requires clearance 3; requester holds {requester_clearance}"],
            irreversible,
        )
    if evidence_count == 0:
        return GateDecision(
            "HOLD",
            "R4_NO_EVIDENCE",
            ["no governed corpus evidence; a human must review before acting"],
            irreversible,
        )
    if conflict:
        return GateDecision(
            "HOLD",
            "R5_CONFLICT",
            ["conflicting source signals; a human must reconcile them"],
            irreversible,
        )
    if irreversible:
        return GateDecision(
            "HOLD",
            "R6_IRREVERSIBLE",
            ["irreversible action; human plan approval (gate 1) required before execution"],
            irreversible,
        )
    return GateDecision(
        "ALLOW", "R7_ALLOW", ["reversible, evidenced, within clearance"], irreversible
    )
