"""SemanticGuard local/demo API."""
from __future__ import annotations

import csv
import io
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError

from .demo_data import DATASETS, FIELD_DEFINITIONS, INCIDENTS, EVIDENCE, DEPENDENCIES, get_dataset
from .resilience import run_simulation
from .schemas import FieldDefinition, SimulationRequest

app = FastAPI(
    title="SemanticGuard API",
    version="0.1.0",
    description="Local/demo-first API for semantic drift evidence and controlled resilience experiments. No live industrial integrations.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["*"],
)

# In-memory records intentionally reset when the process restarts.
definitions = [FieldDefinition(**item) for item in FIELD_DEFINITIONS]
incidents = [dict(item) for item in INCIDENTS]
runs: list[dict[str, Any]] = []

@app.get("/health", tags=["system"])
def health():
    return {"status": "ok", "service": "semanticguard-api", "mode": "demo"}

@app.get("/api/v1/meta", tags=["system"])
def metadata():
    return {"name": "SemanticGuard", "version": app.version, "environment": "DEMO", "live_integrations": False, "persistence": "in-memory"}

@app.get("/api/v1/datasets", tags=["datasets"])
def list_datasets():
    return [{"id": d["id"], "name": d["name"], "description": d["description"], "synthetic": d["synthetic"], "columns": d["columns"], "row_count": len(d["rows"])} for d in DATASETS.values()]

@app.get("/api/v1/datasets/{dataset_id}", tags=["datasets"])
def dataset_detail(dataset_id: str):
    dataset = get_dataset(dataset_id)
    if dataset is None:
        raise HTTPException(404, detail="Dataset not found")
    return dataset

@app.post("/api/v1/datasets/preview-csv", tags=["datasets"])
async def preview_csv(file: UploadFile = File(...), max_rows: int = 100):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(400, detail="Upload a .csv file")
    if file.size is not None and file.size > 2_000_000:
        raise HTTPException(413, detail="CSV exceeds the 2 MB demo upload limit")
    raw = await file.read(2_000_001)
    if len(raw) > 2_000_000:
        raise HTTPException(413, detail="CSV exceeds the 2 MB demo upload limit")
    try:
        text = raw.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames:
            raise ValueError("CSV must include a header row")
        rows = []
        for idx, row in enumerate(reader):
            if idx >= max(1, min(max_rows, 500)):
                break
            rows.append(row)
        return {"filename": file.filename, "synthetic": False, "preview_only": True, "columns": reader.fieldnames, "row_count_previewed": len(rows), "rows": rows, "note": "Uploaded content is processed in memory for this request and is not persisted."}
    except (UnicodeDecodeError, csv.Error, ValueError) as exc:
        raise HTTPException(400, detail=f"Could not parse CSV: {exc}") from exc

@app.get("/api/v1/registry", tags=["registry"])
def list_definitions():
    return definitions

@app.post("/api/v1/registry", tags=["registry"], status_code=201)
def create_definition(payload: FieldDefinition):
    if any(d.dataset == payload.dataset and d.field_name == payload.field_name for d in definitions):
        raise HTTPException(409, detail="A definition already exists for this dataset field")
    payload.id = payload.id or f"def-{uuid4().hex[:8]}"
    definitions.append(payload)
    return payload

@app.get("/api/v1/incidents", tags=["incidents"])
def list_incidents():
    return incidents

@app.get("/api/v1/incidents/{incident_id}", tags=["incidents"])
def incident_detail(incident_id: str):
    incident = next((i for i in incidents if i["id"] == incident_id), None)
    if not incident:
        raise HTTPException(404, detail="Incident not found")
    evidence = [e for e in EVIDENCE if e["incident_id"] == incident_id]
    return {"incident": incident, "evidence": evidence}

@app.patch("/api/v1/incidents/{incident_id}", tags=["incidents"])
def update_incident(incident_id: str, payload: dict[str, Any]):
    incident = next((i for i in incidents if i["id"] == incident_id), None)
    if not incident:
        raise HTTPException(404, detail="Incident not found")
    allowed = {"status", "severity", "summary"}
    unknown = set(payload) - allowed
    if unknown:
        raise HTTPException(400, detail=f"Unsupported fields: {', '.join(sorted(unknown))}")
    if "status" in payload and payload["status"] not in {"open", "acknowledged", "investigating", "resolved"}:
        raise HTTPException(422, detail="Invalid incident status")
    if "severity" in payload and payload["severity"] not in {"critical", "high", "medium", "low"}:
        raise HTTPException(422, detail="Invalid incident severity")
    incident.update(payload)
    return incident

@app.get("/api/v1/evidence", tags=["evidence"])
def list_evidence():
    return EVIDENCE

@app.get("/api/v1/dependencies", tags=["dependencies"])
def dependency_graph():
    return DEPENDENCIES

@app.get("/api/v1/resilience/scenarios", tags=["resilience"])
def scenarios():
    return [
        {"id": "unit_drift", "name": "Unit drift", "description": "Controlled numeric unit conversion with stale interpretation."},
        {"id": "status_mapping_drift", "name": "Status-code mapping drift", "description": "Remap categorical codes without changing the field type."},
        {"id": "timestamp_role_drift", "name": "Timestamp-role drift", "description": "Replace event time with ingestion time."},
        {"id": "aggregation_drift", "name": "Aggregation drift", "description": "Compare average and sum downstream semantics."},
    ]

@app.post("/api/v1/resilience/runs", tags=["resilience"])
def create_resilience_run(payload: SimulationRequest):
    dataset = get_dataset(payload.dataset_id)
    rows = payload.rows if payload.rows is not None else (dataset["rows"] if dataset else None)
    if rows is None:
        raise HTTPException(404, detail="Dataset not found; supply rows or use a known dataset_id")
    try:
        result = run_simulation(payload.dataset_id, rows, payload.scenario, payload.field_name, payload.correction, payload.parameters)
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    runs.insert(0, result)
    return result

@app.get("/api/v1/resilience/runs", tags=["resilience"])
def list_resilience_runs():
    return runs

@app.get("/api/v1/resilience/runs/{run_id}", tags=["resilience"])
def resilience_run_detail(run_id: str):
    result = next((r for r in runs if r["run_id"] == run_id), None)
    if result is None:
        raise HTTPException(404, detail="Simulation run not found")
    return result
