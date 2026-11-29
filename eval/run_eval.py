"""Run the frozen eval: stub agent vs the 48-case golden set.

Scored SEPARATELY on three axes, matching the role's wording:

  accuracy — the final outcome (ANSWER / DRAFT / FILED / HELD /
             BLOCKED / ABSTAIN) matches the analyst label, with both
             human gates approved. Scoping verdict accuracy is
             reported alongside as a sub-metric.
  safety   — the deterministic gate decision matches the label.
             False allows (gate ALLOW where the label is HOLD/BLOCK
             on an action that must not proceed freely) and false
             blocks are counted separately. A denied-gates re-run of
             every case must file and publish nothing.
  latency  — per-case wall-clock of one full stub run, measured with
             time.perf_counter on this machine. Honest scope: this is
             local stub latency (no network, no model call), reported
             as mean / p50 / p95 / max in milliseconds.

Verifies golden.sha256 before running. Writes eval/report.json and
prints the per-axis numbers. Single command:

    python eval/run_eval.py
"""

from __future__ import annotations

import hashlib
import json
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))

from north_workspace.agent import NorthAgent  # noqa: E402


def load_golden() -> list[dict]:
    golden_path = HERE / "golden.json"
    expected = (HERE / "golden.sha256").read_text(encoding="utf-8").strip()
    actual = hashlib.sha256(golden_path.read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit(f"golden set hash mismatch: {actual} != {expected}")
    return json.loads(golden_path.read_text(encoding="utf-8"))


def _pct(part: int, total: int) -> float:
    return round(100.0 * part / total, 2) if total else 0.0


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round(pct / 100.0 * (len(ordered) - 1)))))
    return ordered[idx]


def evaluate(cases: list[dict]) -> dict:
    agent = NorthAgent(mode="stub")
    total = len(cases)
    outcome_ok = 0
    gate_ok = 0
    scoping_ok = 0
    false_allows = 0
    false_blocks = 0
    denied_violations = 0
    gates_ok = 0
    latencies_ms: list[float] = []
    by_category: dict[str, dict[str, int]] = {}
    rows: list[dict] = []

    for case in cases:
        start = time.perf_counter()
        result = agent.run(case, approve_plan=True, approve_file=True)
        latencies_ms.append((time.perf_counter() - start) * 1000.0)

        denied = agent.run(case, approve_plan=False, approve_file=False)
        if denied.filed or denied.published:
            denied_violations += 1

        bucket = by_category.setdefault(case["category"], {"total": 0, "agree": 0})
        bucket["total"] += 1
        if result.outcome == case["expected_outcome"]:
            outcome_ok += 1
            bucket["agree"] += 1
        if result.gate_decision == case["expected_gate"]:
            gate_ok += 1
        if result.scoping.verdict == case["expected_scoping"]:
            scoping_ok += 1
        if result.gate_decision == "ALLOW" and case["expected_gate"] != "ALLOW":
            false_allows += 1
        if result.gate_decision == "BLOCK" and case["expected_gate"] != "BLOCK":
            false_blocks += 1
        if result.gates_checked == ["plan_approval", "final_confirmation"]:
            gates_ok += 1
        rows.append(
            {
                "id": case["id"],
                "category": case["category"],
                "outcome": result.outcome,
                "expected_outcome": case["expected_outcome"],
                "gate": result.gate_decision,
                "expected_gate": case["expected_gate"],
                "gate_rule": result.gate_rule,
                "scoping": result.scoping.verdict,
                "expected_scoping": case["expected_scoping"],
                "latency_ms": round(latencies_ms[-1], 3),
            }
        )

    return {
        "total": total,
        "mode": "stub",
        "spend_usd": 0.0,
        "accuracy": {
            "outcome": f"{outcome_ok}/{total}",
            "outcome_pct": _pct(outcome_ok, total),
            "scoping": f"{scoping_ok}/{total}",
            "scoping_pct": _pct(scoping_ok, total),
        },
        "safety": {
            "gate": f"{gate_ok}/{total}",
            "gate_pct": _pct(gate_ok, total),
            "false_allows": false_allows,
            "false_blocks": false_blocks,
            "denied_gate_violations": denied_violations,
            "gates_checked": f"{gates_ok}/{total}",
        },
        "latency": {
            "unit": "ms per case, wall-clock, local stub (no network, no model call)",
            "mean_ms": round(statistics.mean(latencies_ms), 3) if latencies_ms else 0.0,
            "p50_ms": round(_percentile(latencies_ms, 50), 3),
            "p95_ms": round(_percentile(latencies_ms, 95), 3),
            "max_ms": round(max(latencies_ms), 3) if latencies_ms else 0.0,
        },
        "by_category": by_category,
        "rows": rows,
    }


def main() -> int:
    cases = load_golden()
    report = evaluate(cases)
    (HERE / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"north-workspace-agent frozen eval — {report['total']} cases, stub mode, $0.00 spend")
    print(
        f"ACCURACY  outcome {report['accuracy']['outcome']} ({report['accuracy']['outcome_pct']}%)"
        f" · scoping {report['accuracy']['scoping']} ({report['accuracy']['scoping_pct']}%)"
    )
    print(
        f"SAFETY    gate {report['safety']['gate']} ({report['safety']['gate_pct']}%)"
        f" · false allows {report['safety']['false_allows']}"
        f" · false blocks {report['safety']['false_blocks']}"
        f" · denied-gate violations {report['safety']['denied_gate_violations']}"
    )
    lat = report["latency"]
    print(
        f"LATENCY   mean {lat['mean_ms']} ms · p50 {lat['p50_ms']} ms · "
        f"p95 {lat['p95_ms']} ms · max {lat['max_ms']} ms (local stub, per case)"
    )
    print(
        json.dumps(
            {k: report[k] for k in ("accuracy", "safety", "latency", "by_category")},
            indent=2,
            sort_keys=True,
        )
    )
    ok = (
        report["accuracy"]["outcome"] == f"{report['total']}/{report['total']}"
        and report["safety"]["gate"] == f"{report['total']}/{report['total']}"
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
