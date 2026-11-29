"""Scoping tests: reuse / extend / build against the real catalog."""

from __future__ import annotations

from north_workspace.scoping import classify, load_catalog


def test_catalog_loads_with_six_skills():
    skills = load_catalog()
    assert len(skills) == 6
    assert all({"id", "name", "owner", "domains", "request_types"} <= set(s) for s in skills)


def test_catalogued_request_type_is_reuse():
    d = classify("policy_lookup", "compliance")
    assert d.verdict == "REUSE" and d.matched_skill == "SK-01" and d.coverage_pct >= 85


def test_new_request_type_in_a_known_domain_is_extend():
    d = classify("vendor_review_draft", "operations")
    assert d.verdict == "EXTEND" and d.matched_skill == "SK-02" and 40 <= d.coverage_pct <= 70


def test_unknown_domain_is_build():
    d = classify("custody_question", "crypto")
    assert d.verdict == "BUILD" and d.matched_skill is None and d.coverage_pct <= 35


def test_every_verdict_carries_reasoning():
    for verdict_args in [("policy_lookup", "compliance"), ("new_type", "risk"), ("x", "crypto")]:
        assert classify(*verdict_args).reasoning


def test_classification_is_deterministic():
    assert classify("lending_checklist", "lending") == classify("lending_checklist", "lending")
