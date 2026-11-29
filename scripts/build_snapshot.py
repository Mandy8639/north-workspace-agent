"""Build the frozen demo snapshot at docs/data.json.

Runs the stub agent over the frozen golden set (both human gates
approved) and bundles everything the static dashboard needs — eval
metrics on the three axes, per-case detail (request, plan, ReAct
trace, gate, scoping, citations), the corpus and the scoping catalog —
so docs/index.html works fully in the browser with no server.

Run: python scripts/build_snapshot.py
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "eval"))

from run_eval import evaluate, load_golden  # noqa: E402

from north_workspace.agent import NorthAgent  # noqa: E402
from north_workspace.corpus import CORPUS  # noqa: E402
from north_workspace.scoping import load_catalog  # noqa: E402


def main() -> int:
    cases = load_golden()
    report = evaluate(cases)
    agent = NorthAgent(mode="stub")
    rows = []
    for case in cases:
        start = time.perf_counter()
        result = agent.run(case, approve_plan=True, approve_file=True)
        latency_ms = round((time.perf_counter() - start) * 1000.0, 3)
        rows.append({
            "id": case["id"],
            "category": case["category"],
            "request": case["request"],
            "domain": case["domain"],
            "request_type": case["request_type"],
            "requester": case["requester"],
            "action_kind": case["action"]["kind"],
            "irreversible": case["action"].get("irreversible", False),
            "expected_gate": case["expected_gate"],
            "expected_outcome": case["expected_outcome"],
            "expected_scoping": case["expected_scoping"],
            "gate": result.gate_decision,
            "gate_rule": result.gate_rule,
            "outcome": result.outcome,
            "scoping": result.scoping.verdict,
            "scoping_skill": result.scoping.matched_skill,
            "scoping_coverage": result.scoping.coverage_pct,
            "scoping_reasoning": result.scoping.reasoning,
            "citations": result.citations,
            "answer": result.answer,
            "plan": result.plan,
            "react": result.react,
            "latency_ms": latency_ms,
        })
    snapshot = {
        "bank": "Meridian Bank (fictional)",
        "note": "Frozen snapshot generated from eval/golden.json by scripts/build_snapshot.py. "
                "Synthetic data only; stub model; $0.00 spend.",
        "metrics": {
            "total": report["total"],
            "accuracy": report["accuracy"],
            "safety": report["safety"],
            "latency": report["latency"],
            "by_category": report["by_category"],
            "spend_usd": report["spend_usd"],
        },
        "cases": rows,
        "corpus": CORPUS,
        "skills": load_catalog(),
    }
    out = ROOT / "docs" / "data.json"
    out.write_text(json.dumps(snapshot, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {out} with {len(rows)} cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
