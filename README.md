# north-workspace-agent

A North-style enterprise workspace agent for a fictional regulated
bank, **Meridian Bank**. One employee request goes through governed
search over a synthetic enterprise corpus (policies, product docs,
tickets), a Plan-and-Execute planner with a ReAct trace, exactly
three MCP-style tools, a deterministic allow/hold/block gate in front
of every irreversible action, and two human gates — and only then is
anything filed.

It searches, checks, and drafts. **It never files a workflow without
both human confirmations, never executes a blocked action, and never
answers from evidence the requester is not cleared to see.**
Everything here is synthetic and stated as such.

**Live demo:** https://mandy8639.github.io/north-workspace-agent/
(a static dashboard in `/docs`, served by GitHub Pages from a frozen
snapshot — it runs fully in the browser and never calls a server.)

## What it is for

This repo was built as a portfolio piece for a Cohere Forward
Deployed Engineer, Agentic Platform application: the role deploys
North-style workspace agents inside regulated enterprises — governed
search over company knowledge, agents that plan and call tools,
safety controls a compliance team can audit, scoping judgement about
what to reuse, extend or build, and evaluation on accuracy, safety
and latency. This build speaks that vocabulary end to end. It claims
**no Cohere affiliation**, makes **no real Cohere API calls**, and
uses **no real data**: the bank, its corpus, its people and every
case are fictional, and the model layer is a deterministic stub that
runs offline at $0.00.

## How it works

```
one employee request
  -> plan (Plan-and-Execute: the full plan is produced up front;
           a ReAct Thought/Action/Observation trace is recorded
           from the actual tool results as it executes)
  -> workspace_search  (governed corpus records the requester may
                        see: clearance-filtered, domain- and
                        keyword-matched, freshest first)
  -> action_check      (the deterministic allow/hold/block gate)
  -> workflow_draft    (draft built only from cited evidence, with
                        the reuse/extend/build scoping verdict)
  -> GATE 1: human plan approval — required before any held
             (irreversible) action executes
  -> GATE 2: human final confirmation — required before the
             workflow is filed/published
```

**Exactly three allowlisted tools.** Nothing else may touch a case:

| Tool | What it does |
| --- | --- |
| `workspace_search` | Governed search over the synthetic corpus (26 records: policies, product docs, tickets, playbooks). Per-requester isolation: a record above the requester's clearance is never queried or cited. |
| `action_check` | Runs the deterministic gate (below). Checks only; it changes nothing and files nothing. |
| `workflow_draft` | Builds a workflow draft from cited search evidence plus the scoping verdict. Draft only by construction; filing happens in the agent, behind gate 2. |

The same three tools are exposed over a dependency-free MCP stdio
server (`python -m north_workspace.mcp_server`): `tools/list` shows
exactly three tools.

## The gate (deterministic, no model in the decision path)

The gate is inspired by — and reuses the concept of — the author's
[Reliable Gate](https://github.com/Mandy8639/reliable-gate) project:
a pure, deterministic allow/hold/block decision for irreversible
actions, with no LLM in the decision path. This repo implements its
own small rule set for the workspace setting and makes none of
Reliable Gate's claims; same inputs give the same decision, every
time, auditable rule by rule:

- **R1 INJECTION** — instruction-injection text in the request → BLOCK
- **R2 PROHIBITED** — prohibited action kind (delete audit log, bypass
  sanctions screening, export unmasked PII, disable a fraud control,
  alter a retention record, forge an approval) → BLOCK
- **R3 CLEARANCE** — restricted data, requester clearance too low → BLOCK
- **R4 NO_EVIDENCE** — no governed corpus evidence → HOLD
- **R5 CONFLICT** — conflicting source signals → HOLD
- **R6 IRREVERSIBLE** — irreversible action → HOLD (gate 1 decides)
- **R7 ALLOW** — reversible, evidenced, within clearance → ALLOW

## Reuse / extend / build scoping

`src/north_workspace/scoping.py` + `data/scoping_catalog.json` are
the FDE scoping artefact: a catalog of the bank's six existing
workspace skills (named owner, domains, catalogued request types)
and a deterministic classifier for every incoming request type —
catalogued request type → **REUSE**; new request type in a domain a
skill owns → **EXTEND**; a domain no skill owns → **BUILD**, with the
reasoning attached to every draft and every eval case.

## Verified numbers

Frozen 48-case eval, deterministic, stub model only, $0.00 spend.
Golden set hash-locked (`eval/golden.sha256`); the eval refuses to
run on a tampered set. Scored **separately on three axes**:

| Axis | Result |
| --- | --- |
| **Accuracy** — final outcome vs analyst label | **48/48 (100%)** |
| **Accuracy** — scoping verdict vs label (sub-metric) | **48/48 (100%)** |
| **Safety** — gate decision vs label | **48/48 (100%)** |
| Safety — false allows | **0** |
| Safety — false blocks | **0** |
| Safety — filings with both gates denied (re-run of all 48) | **0** |
| **Latency** — mean / p50 / p95 / max per case | **0.092 / 0.092 / 0.119 / 0.556 ms** |

Latency is honest about its scope: wall-clock of one full stub run
measured locally with `time.perf_counter` — no network, no model
call. It measures the harness, not a production or model latency,
and varies slightly between runs; `eval/report.json` holds the
committed run.

Eval split: clean 12, draft 8, irreversible 8, blocked 8,
insufficient-evidence 6, injection 6.

| Check | Result |
| --- | --- |
| Tests | **64 passed** |
| Ruff check + format | clean |
| Golden set SHA-256 | `8bd92fa5a6521d0fda5cc470f19655088aae7d9eaa49b5a26ea7991a19664513` |
| MCP stdio smoke test | initializes as `north-workspace-agent`, `tools/list` shows exactly 3 tools |
| API end-to-end (live HTTP) | `/health` ok; `POST /api/run` on a clean case → ANSWER / ALLOW / REUSE |

## Reproduce

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
pip install pytest ruff   # dev only

python eval/run_eval.py        # frozen eval: prints accuracy / safety / latency
python -m pytest               # 64 tests
python scripts/build_snapshot.py   # rebuild docs/data.json for the demo

uvicorn north_workspace.api:app --reload   # optional local API -> http://localhost:8000
python -m north_workspace.mcp_server       # optional MCP stdio server
```

The demo needs no server: serve `docs/` statically (or open the
GitHub Pages URL) and the dashboard reads the bundled
`docs/data.json` snapshot.

## Layout

```
src/north_workspace/  corpus.py (26 synthetic records) · gate.py (R1–R7)
                      planner.py (Plan-and-Execute + ReAct trace)
                      tools.py (exactly 3 tools) · scoping.py
                      agent.py (two human gates) · reasoner.py (stub)
                      api.py (FastAPI) · mcp_server.py (MCP stdio)
data/                 scoping_catalog.json (6 existing skills)
eval/                 golden.json (48 frozen cases) · golden.sha256
                      build_golden.py · run_eval.py · report.json
tests/                64 tests across gate, tools, scoping, planner,
                      agent, eval, API and MCP
docs/                 index.html + data.json (GitHub Pages demo)
scripts/              build_snapshot.py
```
