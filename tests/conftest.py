"""Shared fixtures: the frozen golden cases."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

GOLDEN = Path(__file__).resolve().parents[1] / "eval" / "golden.json"


@pytest.fixture(scope="session")
def golden_cases() -> list[dict]:
    return json.loads(GOLDEN.read_text(encoding="utf-8"))


@pytest.fixture()
def clean_case(golden_cases: list[dict]) -> dict:
    return next(c for c in golden_cases if c["id"] == "NW-001")


@pytest.fixture()
def irreversible_case(golden_cases: list[dict]) -> dict:
    return next(c for c in golden_cases if c["id"] == "NW-021")
