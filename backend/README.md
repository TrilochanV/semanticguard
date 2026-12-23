# SemanticGuard Backend

A local/demo-first FastAPI service for the SemanticGuard frontend. It contains synthetic seed data and deterministic simulations; it does **not** connect to live industrial systems.

## Requirements

Python 3.11+ recommended.

```bash
cd backend
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- API docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health
- OpenAPI JSON: http://127.0.0.1:8000/openapi.json

Run tests from the backend directory:

```bash
pytest -q
```

## Main endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health and demo-mode marker |
| GET | `/api/v1/meta` | API/environment metadata |
| GET | `/api/v1/datasets` | Dataset catalog |
| GET | `/api/v1/datasets/{dataset_id}` | Synthetic sample dataset |
| POST | `/api/v1/datasets/preview-csv` | In-memory CSV preview (2 MB limit) |
| GET / POST | `/api/v1/registry` | List or create semantic field definitions |
| GET | `/api/v1/incidents` | List seeded incidents |
| GET / PATCH | `/api/v1/incidents/{incident_id}` | Read/update demo incident status or summary |
| GET | `/api/v1/evidence` | Seeded evidence examples |
| GET | `/api/v1/dependencies` | Example directed dependency graph |
| GET | `/api/v1/resilience/scenarios` | Supported simulation scenarios |
| POST | `/api/v1/resilience/runs` | Execute controlled simulation |
| GET | `/api/v1/resilience/runs` | List runs created since server start |
| GET | `/api/v1/resilience/runs/{run_id}` | Read one run |

## Simulation request example

```json
{
  "dataset_id": "compressor-sensors",
  "scenario": "unit_drift",
  "field_name": "oil_temperature",
  "correction": true
}
```

Supported scenario IDs: `unit_drift`, `status_mapping_drift`, `timestamp_role_drift`, `aggregation_drift`.

## Boundaries

- All seeded data is synthetic and explicitly marked.
- State is in memory and resets when the server restarts.
- CSV preview is not persisted.
- Findings are rule-based signals, not proof of the true meaning of a field.
- Correction checks validate controlled transformations against the sample baseline; they do not modify any external system.
- Authentication, durable storage, real connectors, job queues, and production deployment hardening are not included yet.
