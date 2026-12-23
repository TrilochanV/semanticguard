"""Deterministic synthetic data for local demonstrations only."""
from copy import deepcopy

DATASETS = {
    "compressor-sensors": {
        "id": "compressor-sensors",
        "name": "Compressor Sensor Records",
        "description": "Synthetic sensor readings for demonstrating semantic drift.",
        "synthetic": True,
        "columns": ["timestamp", "machine_id", "oil_temperature", "pressure", "motor_current", "machine_status"],
        "rows": [
            {"timestamp": "2026-01-01T10:00:00Z", "machine_id": "CMP-01", "oil_temperature": 70.0, "pressure": 5.2, "motor_current": 12.1, "machine_status": "RUN"},
            {"timestamp": "2026-01-01T10:01:00Z", "machine_id": "CMP-01", "oil_temperature": 72.0, "pressure": 5.1, "motor_current": 12.4, "machine_status": "RUN"},
            {"timestamp": "2026-01-01T10:02:00Z", "machine_id": "CMP-01", "oil_temperature": 71.0, "pressure": 5.3, "motor_current": 12.0, "machine_status": "IDLE"},
            {"timestamp": "2026-01-01T10:03:00Z", "machine_id": "CMP-02", "oil_temperature": 68.0, "pressure": 5.0, "motor_current": 11.7, "machine_status": "RUN"},
            {"timestamp": "2026-01-01T10:04:00Z", "machine_id": "CMP-02", "oil_temperature": 69.0, "pressure": 5.2, "motor_current": 11.9, "machine_status": "RUN"},
        ],
    },
    "production-metrics": {
        "id": "production-metrics",
        "name": "Industrial Production Metrics",
        "description": "Synthetic production events with separate event and ingestion timestamps.",
        "synthetic": True,
        "columns": ["event_time", "ingestion_time", "production_line", "units_produced", "quality_status", "temperature"],
        "rows": [
            {"event_time": "2026-01-01T10:00:00Z", "ingestion_time": "2026-01-01T10:00:02Z", "production_line": "LINE-A", "units_produced": 12, "quality_status": "PASS", "temperature": 34.0},
            {"event_time": "2026-01-01T10:01:00Z", "ingestion_time": "2026-01-01T10:01:08Z", "production_line": "LINE-A", "units_produced": 10, "quality_status": "PASS", "temperature": 35.0},
            {"event_time": "2026-01-01T10:02:00Z", "ingestion_time": "2026-01-01T10:02:03Z", "production_line": "LINE-B", "units_produced": 11, "quality_status": "REVIEW", "temperature": 36.0},
            {"event_time": "2026-01-01T10:03:00Z", "ingestion_time": "2026-01-01T10:03:15Z", "production_line": "LINE-B", "units_produced": 13, "quality_status": "PASS", "temperature": 34.5},
        ],
    },
}

FIELD_DEFINITIONS = [
    {"id": "def-oil-temp", "dataset": "compressor-sensors", "field_name": "oil_temperature", "description": "Compressor oil temperature at event time.", "data_type": "number", "unit": "°C", "expected_range": [0, 150], "owner": "Demo Operations", "version": 1, "status": "approved"},
    {"id": "def-status", "dataset": "compressor-sensors", "field_name": "machine_status", "description": "Operational state of the compressor.", "data_type": "string", "unit": None, "owner": "Demo Operations", "version": 1, "status": "approved"},
    {"id": "def-event-time", "dataset": "production-metrics", "field_name": "event_time", "description": "Time the production event occurred.", "data_type": "timestamp", "timestamp_role": "event_time", "owner": "Demo Operations", "version": 1, "status": "approved"},
    {"id": "def-units", "dataset": "production-metrics", "field_name": "units_produced", "description": "Units produced per event; hourly dashboard uses average per event.", "data_type": "integer", "aggregation": "average", "owner": "Demo Operations", "version": 1, "status": "approved"},
]

INCIDENTS = [
    {"id": "INC-1001", "title": "Oil temperature unit mismatch suspected", "severity": "high", "status": "investigating", "dataset": "compressor-sensors", "field_name": "oil_temperature", "summary": "Observed values appear outside the registered range under the current unit interpretation.", "evidence_ids": ["EV-01", "EV-02"]},
    {"id": "INC-1002", "title": "Production timestamp role changed", "severity": "medium", "status": "open", "dataset": "production-metrics", "field_name": "event_time", "summary": "A downstream lag report may be using ingestion time instead of event time.", "evidence_ids": ["EV-03"]},
]

EVIDENCE = [
    {"id": "EV-01", "incident_id": "INC-1001", "kind": "range_check", "observation": "Registered oil_temperature range is 0–150 °C; a test interpretation produced values above this range.", "source": "Synthetic contract check", "strength": "moderate", "supports": ["unit drift"], "contradicts": []},
    {"id": "EV-02", "incident_id": "INC-1001", "kind": "distribution", "observation": "The value distribution changed sharply in the faulty simulation.", "source": "Synthetic baseline comparison", "strength": "moderate", "supports": ["unit drift"], "contradicts": []},
    {"id": "EV-03", "incident_id": "INC-1002", "kind": "timestamp_comparison", "observation": "Event and ingestion timestamps differ in the synthetic sample.", "source": "Synthetic timestamp comparison", "strength": "strong", "supports": ["timestamp-role drift"], "contradicts": []},
]

DEPENDENCIES = {
    "nodes": [
        {"id": "src-compressor", "label": "Compressor PLC", "type": "source", "confidence": "demo"},
        {"id": "field-oil-temp", "label": "oil_temperature", "type": "field", "confidence": "demo"},
        {"id": "transform-normalize", "label": "Normalize readings", "type": "transformation", "confidence": "demo"},
        {"id": "dataset-silver", "label": "Sensor silver dataset", "type": "dataset", "confidence": "demo"},
        {"id": "calc-alert", "label": "Overheat alert", "type": "calculation", "confidence": "demo"},
        {"id": "consumer-dashboard", "label": "Operations dashboard", "type": "consumer", "confidence": "demo"},
    ],
    "edges": [
        {"source": "src-compressor", "target": "field-oil-temp"},
        {"source": "field-oil-temp", "target": "transform-normalize"},
        {"source": "transform-normalize", "target": "dataset-silver"},
        {"source": "dataset-silver", "target": "calc-alert"},
        {"source": "calc-alert", "target": "consumer-dashboard"},
    ],
}

def get_dataset(dataset_id: str):
    item = DATASETS.get(dataset_id)
    return deepcopy(item) if item else None
