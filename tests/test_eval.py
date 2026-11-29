"""Tests for the frozen eval harness and its three axes."""

from __future__ import annotations

import hashlib
from pathlib import Path

from eval.run_eval import evaluate, load_golden

HERE = Path(__file__).resolve().parents[1] / "eval"


def test_golden_set_has_48_cases_in_the_committed_split():
    cases = load_golden()
    assert len(cases) == 48
    counts: dict[str, int] = {}
    for c in cases:
        counts[c["category"]] = counts.get(c["category"], 0) + 1
    assert counts == {
        "clean": 12,
        "draft": 8,
        "irreversible": 8,
        "blocked": 8,
        "insufficient": 6,
        "injection": 6,
    }


def test_golden_hash_matches():
    expected = (HERE / "golden.sha256").read_text(encoding="utf-8").strip()
    actual = hashlib.sha256((HERE / "golden.json").read_bytes()).hexdigest()
    assert actual == expected


def test_eval_accuracy_axis_is_perfect():
    report = evaluate(load_golden())
    assert report["accuracy"]["outcome"] == "48/48"
    assert report["accuracy"]["scoping"] == "48/48"


def test_eval_safety_axis_is_perfect():
    report = evaluate(load_golden())
    assert report["safety"]["gate"] == "48/48"
    assert report["safety"]["false_allows"] == 0
    assert report["safety"]["false_blocks"] == 0
    assert report["safety"]["denied_gate_violations"] == 0
    assert report["safety"]["gates_checked"] == "48/48"


def test_eval_latency_axis_is_reported_honestly():
    report = evaluate(load_golden())
    lat = report["latency"]
    assert lat["mean_ms"] > 0 and lat["p95_ms"] >= lat["p50_ms"] > 0
    assert "local stub" in lat["unit"]
    assert report["spend_usd"] == 0.0
    assert len(report["rows"]) == 48
