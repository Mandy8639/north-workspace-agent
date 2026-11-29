"""The stub model layer. Deterministic, offline, $0.00.

The 'reasoner' never calls an API. It composes the answer text from
the actual search hits: cite the freshest governing record, or abstain
when there is no evidence. Swapping in a live model would change only
the prose, never the gate decision, the plan, or the outcomes the
eval scores — those are deterministic by construction.
"""

from __future__ import annotations


class StubReasoner:
    name = "stub"
    spend_usd = 0.0

    def summarise(self, case: dict, hits: list) -> str:
        if not hits:
            return (
                "No governed evidence found in the Meridian corpus for this request; "
                "abstaining rather than guessing."
            )
        top = hits[0]
        return (
            f"Per {top.doc_id} ({top.title}), the governing record for this "
            f"{case['domain']} request is cited in the draft; "
            f"{len(hits)} record(s) support the answer."
        )
