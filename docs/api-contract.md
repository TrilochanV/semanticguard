# Frontend ↔ Backend API Contract

Base URL during local development: `http://127.0.0.1:8000`

All endpoints return JSON except the CSV upload endpoint, which accepts multipart form data. The service is currently demo-only; data and run history are held in memory.

## Dataset

- `GET /api/v1/datasets` — list dataset metadata, columns and row count.
- `GET /api/v1/datasets/{dataset_id}` — get a sample dataset including rows.
- `POST /api/v1/datasets/preview-csv` — multipart field `file`; optional `max_rows` query parameter. Maximum upload size is 2 MB and at most 500 preview rows are returned. The uploaded file is not persisted.

Dataset IDs: `compressor-sensors`, `production-metrics`.

## Registry

- `GET /api/v1/registry`
- `POST /api/v1/registry`

Definition fields: `id`, `dataset`, `field_name`, `description`, `data_type`, optional `unit`, `expected_range`, `timestamp_role`, `aggregation`, `owner`, `version`, `status`.

## Incidents and evidence

- `GET /api/v1/incidents`
- `GET /api/v1/incidents/{incident_id}` — returns `{ "incident": ..., "evidence": [...] }`.
- `PATCH /api/v1/incidents/{incident_id}` — accepts only `status`, `severity`, `summary`.
- `GET /api/v1/evidence`
- `GET /api/v1/dependencies` — returns `nodes` and `edges`.

## Resilience Lab

- `GET /api/v1/resilience/scenarios`
- `POST /api/v1/resilience/runs`
- `GET /api/v1/resilience/runs`
- `GET /api/v1/resilience/runs/{run_id}`

Example request:

```json
{
  "dataset_id": "compressor-sensors",
  "scenario": "unit_drift",
  "field_name": "oil_temperature",
  "correction": true,
  "parameters": {}
}
```

To run timestamp-role drift, use `production-metrics` with `field_name: "event_time"`. Optional custom `rows` may be sent instead of using a seeded dataset. Supported scenarios: `unit_drift`, `status_mapping_drift`, `timestamp_role_drift`, `aggregation_drift`.

## Error shape

FastAPI uses the standard `detail` field for handled errors; validation errors return a `detail` array. Frontend clients should display a readable message and preserve the user's inputs after a failed request.

## Frontend integration note

Use a configurable environment variable such as `NEXT_PUBLIC_SEMANTICGUARD_API_URL=http://127.0.0.1:8000` in the separate Next.js frontend. Never put private credentials in a `NEXT_PUBLIC_*` variable. Do not present seeded records as live industrial telemetry.
