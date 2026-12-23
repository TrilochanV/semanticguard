# SemanticGuard

SemanticGuard is a semantic-reliability and resilience-testing platform for industrial data pipelines. It aims to identify potential changes in the meaning of data fields, record supporting evidence, explore downstream dependencies, and verify candidate fixes using controlled replay.

> **Current status:** early development. The backend foundation is a local/demo-first API. It does not connect to or modify live industrial systems.

## Repository layout

- `backend/` — FastAPI API and deterministic semantic-fault simulation.
- `docs/` — architecture, API, dataset provenance and evaluation notes.
- `frontend/` — reserved for the independently developed frontend; not included yet.

## Backend quick start

Requirements: Python 3.11 or later.

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for interactive API documentation and http://127.0.0.1:8000/health for health status.

The initial version uses in-memory demo records and requires no database or external credentials. Data resets when the server restarts. Persistence, authentication and real connectors are intentionally deferred until the API contract and workflows are established.

## Initial capabilities

- Health and demo metadata endpoints.
- Dataset catalog with small, clearly labelled synthetic examples.
- Semantic field-definition registry.
- Incident and evidence examples.
- Dependency graph example.
- Four controlled Resilience Lab scenarios: unit drift, status-code mapping drift, timestamp-role drift and aggregation drift.
- Baseline/faulty comparison and candidate correction verification in an isolated deterministic simulation.
- Pytest tests for key detection and simulation rules.

## Important limitations

The sample datasets and seeded records are synthetic demonstration data, not evidence from a real factory. A simulated detection result is not a validated production diagnosis. Do not use this prototype to change live systems or make safety-critical decisions.

See [backend/README.md](backend/README.md) and [docs/architecture.md](docs/architecture.md) for details.
