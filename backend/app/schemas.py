"""Pydantic schemas for the SemanticGuard demo API."""
from __future__ import annotations

from typing import Any, Literal
from uuid import uuid4
from pydantic import BaseModel, Field


Scenario = Literal["unit_drift", "status_mapping_drift", "timestamp_role_drift", "aggregation_drift"]


class FieldDefinition(BaseModel):
    id: str = Field(default_factory=lambda: f"def-{uuid4().hex[:8]}")
    dataset: str
    field_name: str
    description: str
    data_type: str
    unit: str | None = None
    expected_range: list[float] | None = None
    timestamp_role: str | None = None
    aggregation: str | None = None
    owner: str = "Demo Operations"
    version: int = 1
    status: Literal["approved", "proposed", "draft"] = "approved"


class Incident(BaseModel):
    id: str
    title: str
    severity: Literal["critical", "high", "medium", "low"]
    status: Literal["open", "acknowledged", "investigating", "resolved"]
    dataset: str
    field_name: str
    summary: str
    evidence_ids: list[str] = Field(default_factory=list)


class Evidence(BaseModel):
    id: str
    incident_id: str
    kind: str
    observation: str
    source: str
    strength: Literal["strong", "moderate", "weak", "unknown"] = "moderate"
    supports: list[str] = Field(default_factory=list)
    contradicts: list[str] = Field(default_factory=list)


class SimulationRequest(BaseModel):
    dataset_id: str = "compressor-sensors"
    scenario: Scenario
    field_name: str | None = None
    correction: bool = True
    rows: list[dict[str, Any]] | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)


class CorrectionCheck(BaseModel):
    name: str
    passed: bool
    details: str


class SimulationResponse(BaseModel):
    run_id: str
    status: Literal["simulated"]
    dataset_id: str
    scenario: Scenario
    field_name: str
    detector_findings: list[dict[str, Any]]
    baseline_summary: dict[str, Any]
    faulty_summary: dict[str, Any]
    corrected_summary: dict[str, Any] | None
    correction_checks: list[CorrectionCheck]
    limitations: list[str]
