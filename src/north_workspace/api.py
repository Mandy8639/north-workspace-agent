"""FastAPI backend: run a case, inspect the corpus, scoping and audit.

Run: uvicorn north_workspace.api:app --reload  ->  http://localhost:8000
The API is a local convenience only; the GitHub Pages demo in /docs
works fully in the browser from a frozen snapshot and never calls it.
"""

from __future__ import annotations

from dataclasses import asdict

from fastapi import FastAPI
from pydantic import BaseModel

from north_workspace.agent import NorthAgent
from north_workspace.corpus import CORPUS
from north_workspace.scoping import load_catalog
from north_workspace.tools import ALLOWED_TOOLS

app = FastAPI(title="north-workspace-agent", version="0.1.0")
_agent = NorthAgent(mode="stub")


class RunRequest(BaseModel):
    case: dict
    approve_plan: bool = False
    approve_file: bool = False


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "mode": "stub", "spend_usd": 0.0, "tools": ALLOWED_TOOLS}


@app.get("/api/tools")
def tools() -> dict:
    return {"tools": ALLOWED_TOOLS, "count": len(ALLOWED_TOOLS)}


@app.get("/api/corpus")
def corpus() -> dict:
    return {"documents": CORPUS, "count": len(CORPUS)}


@app.get("/api/scoping")
def scoping() -> dict:
    return {"skills": load_catalog()}


@app.post("/api/run")
def run(req: RunRequest) -> dict:
    result = _agent.run(req.case, approve_plan=req.approve_plan, approve_file=req.approve_file)
    return asdict(result)


@app.get("/api/audit")
def audit() -> dict:
    entries = _agent.audit_log()
    return {"entries": entries, "count": len(entries)}
