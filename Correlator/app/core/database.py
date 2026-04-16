from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterator


def utcnow() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


class Database:
    def __init__(self, path: str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._initialize()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = sqlite3.connect(self.path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
                conn.commit()
            finally:
                conn.close()

    def _initialize(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    scenario_id TEXT NOT NULL,
                    run_started_at TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    status TEXT NOT NULL,
                    active INTEGER NOT NULL DEFAULT 0,
                    triggered_at TEXT,
                    correlation_status TEXT,
                    metadata_json TEXT NOT NULL DEFAULT '{}'
                );

                CREATE TABLE IF NOT EXISTS signals (
                    signal_id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    source_tool TEXT NOT NULL,
                    source_alert_id TEXT,
                    title TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    service TEXT NOT NULL,
                    journey TEXT NOT NULL,
                    component TEXT NOT NULL,
                    host_or_object TEXT NOT NULL,
                    symptom_family TEXT NOT NULL,
                    metric_type TEXT NOT NULL,
                    mapped_candidate_slo TEXT NOT NULL,
                    validation_status TEXT NOT NULL,
                    raw_payload_json TEXT NOT NULL,
                    tags_json TEXT NOT NULL DEFAULT '{}'
                );

                CREATE TABLE IF NOT EXISTS incidents (
                    incident_id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    incident_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    service TEXT NOT NULL,
                    journey TEXT NOT NULL,
                    mapped_slo TEXT NOT NULL,
                    confidence_score REAL NOT NULL,
                    grouped_signal_count INTEGER NOT NULL,
                    grouped_signal_ids_json TEXT NOT NULL,
                    grouped_sources_json TEXT NOT NULL,
                    matched_features_json TEXT NOT NULL,
                    reason_for_correlation TEXT NOT NULL,
                    source_evidence_summary TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    correlation_key TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    active INTEGER NOT NULL DEFAULT 1,
                    archived_at TEXT
                );

                CREATE TABLE IF NOT EXISTS slo_state (
                    slo_key TEXT PRIMARY KEY,
                    service TEXT NOT NULL,
                    journey TEXT NOT NULL,
                    mapped_slo TEXT NOT NULL,
                    initial_value REAL NOT NULL,
                    current_value REAL NOT NULL,
                    previous_value REAL NOT NULL,
                    state TEXT NOT NULL,
                    active_incident_id TEXT,
                    run_id TEXT,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS slo_history (
                    history_id TEXT PRIMARY KEY,
                    service TEXT NOT NULL,
                    journey TEXT NOT NULL,
                    mapped_slo TEXT NOT NULL,
                    run_id TEXT,
                    previous_value REAL NOT NULL,
                    current_value REAL NOT NULL,
                    transition_reason TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS paloalto_evidence (
                    evidence_id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    service TEXT NOT NULL,
                    journey TEXT NOT NULL,
                    source TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    metric_value REAL NOT NULL,
                    unit TEXT NOT NULL,
                    event_line TEXT NOT NULL,
                    device_name TEXT NOT NULL,
                    zone_name TEXT NOT NULL,
                    rule_name TEXT NOT NULL,
                    app_id TEXT NOT NULL,
                    destination TEXT NOT NULL,
                    labels_json TEXT NOT NULL DEFAULT '{}'
                );

                CREATE TABLE IF NOT EXISTS deliveries (
                    delivery_id TEXT PRIMARY KEY,
                    run_id TEXT,
                    correlation_key TEXT,
                    target TEXT NOT NULL,
                    status TEXT NOT NULL,
                    request_payload_json TEXT NOT NULL,
                    response_payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    @staticmethod
    def encode(value: Any) -> str:
        return json.dumps(value, sort_keys=True)

    @staticmethod
    def decode(value: str | None) -> Any:
        if not value:
            return {}
        return json.loads(value)
