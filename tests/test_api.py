"""API tests over real HTTP semantics via FastAPI's TestClient."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from north_workspace.api import app


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(app)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok" and body["spend_usd"] == 0.0
    assert body["tools"] == ["workspace_search", "action_check", "workflow_draft"]


def test_tools_endpoint_lists_exactly_three(client):
    body = client.get("/api/tools").json()
    assert body["count"] == 3


def test_corpus_endpoint_serves_the_synthetic_corpus(client):
    body = client.get("/api/corpus").json()
    assert body["count"] >= 20
    assert all("clearance_required" in d for d in body["documents"])


def test_scoping_endpoint_serves_the_catalog(client):
    body = client.get("/api/scoping").json()
    assert len(body["skills"]) == 6


def test_run_endpoint_answers_a_clean_case(client, clean_case):
    r = client.post(
        "/api/run", json={"case": clean_case, "approve_plan": True, "approve_file": True}
    )
    assert r.status_code == 200
    body = r.json()
    assert body["outcome"] == "ANSWER" and body["gate_decision"] == "ALLOW"
    assert body["scoping"]["verdict"] == "REUSE"


def test_run_endpoint_holds_an_irreversible_case_without_gate1(client, irreversible_case):
    r = client.post(
        "/api/run", json={"case": irreversible_case, "approve_plan": False, "approve_file": False}
    )
    body = r.json()
    assert body["outcome"] == "HELD" and body["filed"] is False


def test_audit_endpoint_grows_after_a_run(client, clean_case):
    before = client.get("/api/audit").json()["count"]
    client.post("/api/run", json={"case": clean_case, "approve_plan": True, "approve_file": True})
    after = client.get("/api/audit").json()
    assert after["count"] > before
    assert {e["tool"] for e in after["entries"]} <= {
        "workspace_search",
        "action_check",
        "workflow_draft",
    }
