from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class RunContext(BaseModel):
    run_id: str
    scenario_id: str
    run_started_at: datetime
    mode: str
    status: str


class NormalizedSignal(BaseModel):
    source_tool: str
    source_signal_id: str
    title: str
    severity: str
    timestamp: datetime
    service: str
    journey: str
    component: str
    host_or_object: str
    symptom_family: str
    metric_type: str
    mapped_candidate_slo: str
    run_id: str
    raw_payload: dict[str, Any]
    tags: dict[str, Any] = Field(default_factory=dict)
    source_alert_id: str | None = None
    validation_status: str = "pending"


class CorrelatedIncident(BaseModel):
    incident_id: str
    incident_type: str
    title: str
    service: str
    journey: str
    mapped_slo: str
    confidence_score: float
    grouped_signal_count: int
    grouped_signal_ids: list[str]
    grouped_sources: list[str]
    matched_features: list[str]
    reason_for_correlation: str
    source_evidence_summary: str
    created_at: datetime
    updated_at: datetime
    run_id: str
    correlation_key: str
    severity: str = "1"
    active: bool = True


class SloState(BaseModel):
    service: str
    journey: str
    mapped_slo: str
    initial_value: float
    current_value: float
    previous_value: float
    state: str
    active_incident_id: str | None = None
    run_id: str | None = None
    updated_at: datetime


class PaloAltoEvidenceRecord(BaseModel):
    evidence_id: str
    run_id: str
    timestamp: datetime
    service: str
    journey: str
    source: str
    metric_name: str
    metric_value: float
    unit: str
    event_line: str
    device_name: str
    zone: str
    rule: str
    app_id: str
    destination: str
    labels: dict[str, Any] = Field(default_factory=dict)


class DeliveryRecord(BaseModel):
    delivery_id: str
    run_id: str | None = None
    correlation_key: str | None = None
    target: str
    status: str
    request_payload: dict[str, Any]
    response_payload: dict[str, Any]
    created_at: datetime


class ScenarioTriggerResult(BaseModel):
    run_id: str
    scenario_id: str
    triggered_at: datetime
    dynatrace_signal_ids: list[str]
    paloalto_evidence_ids: list[str]
    incident_id: str | None
    current_slo: float
    correlation_key: str | None = None
