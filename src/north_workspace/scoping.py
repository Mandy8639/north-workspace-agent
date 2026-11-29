"""Reuse / extend / build scoping — the FDE judgement artefact.

When a new request type arrives, a Forward Deployed Engineer first
decides: can an existing skill do this (REUSE), can one be extended
(EXTEND), or must a new agent be built (BUILD)? This module makes that
call deterministically from the skills catalog in
``data/scoping_catalog.json``:

  - the request type is already a catalogued request type of a skill
    -> REUSE  (coverage 85-100)
  - no skill covers the request type, but a skill owns the domain
    -> EXTEND (coverage 40-70): new prompts/evals on an existing skill
  - no skill owns the domain at all
    -> BUILD  (coverage 0-35): new skill, new eval set, new owner

The catalog data lives in data/scoping_catalog.json so the artefact
can be reviewed, diffed and extended without touching code.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

_CATALOG_PATH = Path(__file__).resolve().parents[2] / "data" / "scoping_catalog.json"


def load_catalog(path: Path | None = None) -> list[dict]:
    return json.loads((path or _CATALOG_PATH).read_text(encoding="utf-8"))["skills"]


@dataclass(frozen=True)
class ScopingDecision:
    verdict: str  # REUSE | EXTEND | BUILD
    matched_skill: str | None
    coverage_pct: int
    reasoning: str


def classify(request_type: str, domain: str, catalog: list[dict] | None = None) -> ScopingDecision:
    skills = catalog if catalog is not None else load_catalog()
    for skill in skills:
        if request_type in skill["request_types"]:
            return ScopingDecision(
                "REUSE",
                skill["id"],
                92,
                f"Request type {request_type!r} is already catalogued under "
                f"{skill['id']} ({skill['name']}, owner {skill['owner']}); "
                "reuse it, no new build, existing eval set applies.",
            )
    for skill in skills:
        if domain in skill["domains"]:
            return ScopingDecision(
                "EXTEND",
                skill["id"],
                55,
                f"No skill covers request type {request_type!r}, but {skill['id']} "
                f"({skill['name']}, owner {skill['owner']}) owns the {domain!r} domain; "
                "extend that skill with new prompts and eval cases rather than building anew.",
            )
    return ScopingDecision(
        "BUILD",
        None,
        10,
        f"No existing skill covers request type {request_type!r} or owns the "
        f"{domain!r} domain; scope a new agent: named owner, governed corpus "
        "coverage and a frozen eval set are prerequisites.",
    )
