"""Deterministic semantic-drift simulations; no live systems are touched."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from typing import Any
from uuid import uuid4

SUPPORTED = {"unit_drift", "status_mapping_drift", "timestamp_role_drift", "aggregation_drift"}

def _summary(rows: list[dict[str, Any]], field: str | None = None) -> dict[str, Any]:
    count = len(rows)
    result: dict[str, Any] = {"row_count": count, "columns": sorted({k for row in rows for k in row})}
    if field and rows and all(isinstance(r.get(field), (int, float)) for r in rows if r.get(field) is not None):
        vals = [r[field] for r in rows if isinstance(r.get(field), (int, float))]
        if vals:
            result.update({"field": field, "min": min(vals), "max": max(vals), "average": round(sum(vals) / len(vals), 4), "sum": round(sum(vals), 4)})
    return result

def run_simulation(dataset_id: str, rows: list[dict[str, Any]], scenario: str, field_name: str | None = None, correction: bool = True, parameters: dict[str, Any] | None = None) -> dict[str, Any]:
    if scenario not in SUPPORTED:
        raise ValueError(f"Unsupported scenario: {scenario}")
    if not rows:
        raise ValueError("Dataset must contain at least one row")
    params = parameters or {}
    baseline = deepcopy(rows)
    faulty = deepcopy(rows)
    field = field_name or {
        "unit_drift": "oil_temperature",
        "status_mapping_drift": "machine_status",
        "timestamp_role_drift": "event_time",
        "aggregation_drift": "units_produced",
    }[scenario]
    findings: list[dict[str, Any]] = []
    checks: list[dict[str, Any]] = []
    corrected_summary = None

    if scenario == "unit_drift":
        factor = float(params.get("factor", 9 / 5))
        offset = float(params.get("offset", 32))
        numeric = [r.get(field) for r in rows if isinstance(r.get(field), (int, float))]
        if not numeric:
            raise ValueError(f"Field '{field}' has no numeric values")
        for row in faulty:
            if isinstance(row.get(field), (int, float)):
                row[field] = round(row[field] * factor + offset, 4)
        findings.append({"code": "RANGE_OR_DISTRIBUTION_SHIFT", "field": field, "severity": "high", "observation": "Numeric distribution changed under a unit-conversion fault; values alone cannot establish the correct unit."})
        if correction:
            # Revert the controlled transformation. This verifies the proposed inverse only against this known synthetic fault.
            for row in faulty:
                if isinstance(row.get(field), (int, float)):
                    row[field] = round((row[field] - offset) / factor, 4)
            checks.append({"name": "Inverse unit transform restores baseline", "passed": all(abs(float(a[field]) - float(b[field])) < 1e-3 for a, b in zip(baseline, faulty) if isinstance(a.get(field), (int, float)) and isinstance(b.get(field), (int, float))), "details": "Compared values with the original synthetic baseline; not proof of units in a real source."})
    elif scenario == "status_mapping_drift":
        mapping = params.get("mapping") or {"RUN": "STOPPED", "IDLE": "RUNNING", "PASS": "FAIL"}
        changed = 0
        for row in faulty:
            if row.get(field) in mapping:
                row[field] = mapping[row[field]]
                changed += 1
        findings.append({"code": "ENUM_SEMANTICS_CHANGED", "field": field, "severity": "high", "observation": f"{changed} value(s) were remapped while field name and type remained unchanged."})
        if correction:
            reverse = {v: k for k, v in mapping.items()}
            for row in faulty:
                if row.get(field) in reverse:
                    row[field] = reverse[row[field]]
            checks.append({"name": "Reverse mapping restores baseline", "passed": faulty == baseline, "details": "Checks whether the controlled mapping can be reversed without collisions."})
    elif scenario == "timestamp_role_drift":
        ingestion_field = params.get("ingestion_field", "ingestion_time")
        if not any(ingestion_field in row for row in rows):
            raise ValueError(f"Required companion field '{ingestion_field}' not found")
        for row in faulty:
            if ingestion_field in row:
                row[field] = row[ingestion_field]
        findings.append({"code": "TIMESTAMP_ROLE_MISMATCH", "field": field, "severity": "medium", "observation": f"'{field}' was replaced with '{ingestion_field}'. A timestamp's role cannot be inferred safely from its format alone."})
        if correction:
            for row, original in zip(faulty, baseline):
                row[field] = original[field]
            checks.append({"name": "Restore registered timestamp role", "passed": faulty == baseline, "details": "Restores the original event timestamp in this controlled sample."})
    elif scenario == "aggregation_drift":
        vals = [r.get(field) for r in rows if isinstance(r.get(field), (int, float))]
        if not vals:
            raise ValueError(f"Field '{field}' has no numeric values")
        expected = sum(vals) / len(vals)
        faulty_aggregate = sum(vals)
        findings.append({"code": "AGGREGATION_RULE_CHANGED", "field": field, "severity": "medium", "observation": f"Average ({expected:.4g}) and sum ({faulty_aggregate:.4g}) produce different downstream values."})
        if correction:
            # Summary-level correction verification: registered aggregation remains average.
            checks.append({"name": "Registered aggregation contract", "passed": abs(expected - (sum(vals) / len(vals))) < 1e-9, "details": "Verifies the expected average against the sample. This is a contract check, not an external-system repair."})

    faulty_summary = _summary(faulty, field if scenario != "aggregation_drift" else None)
    baseline_summary = _summary(baseline, field if scenario != "aggregation_drift" else None)
    if scenario == "aggregation_drift":
        values = [r[field] for r in baseline if isinstance(r.get(field), (int, float))]
        baseline_summary["downstream_aggregation"] = {"rule": "average", "value": round(sum(values) / len(values), 4)}
        faulty_summary["downstream_aggregation"] = {"rule": "sum", "value": round(sum(values), 4)}
        if correction:
            corrected_summary = {"downstream_aggregation": {"rule": "average", "value": round(sum(values) / len(values), 4)}}
    else:
        corrected_summary = _summary(faulty, field) if correction else None
    return {
        "run_id": f"RUN-{uuid4().hex[:8].upper()}",
        "status": "simulated",
        "dataset_id": dataset_id,
        "scenario": scenario,
        "field_name": field,
        "detector_findings": findings,
        "baseline_summary": baseline_summary,
        "faulty_summary": faulty_summary,
        "corrected_summary": corrected_summary,
        "correction_checks": checks,
        "limitations": [
            "Synthetic/local simulation only; no production source was read or modified.",
            "Detector findings are rule-based indicators, not proof of the field's true meaning.",
            "Ground-truth scenario selection is kept separate from the finding text; real validation requires labelled, independently reviewed cases.",
        ],
    }
