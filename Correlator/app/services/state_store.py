from __future__ import annotations

from typing import Any

from app.core.database import Database
from app.core.utils import new_id, utcnow
from app.models.schemas import CorrelatedIncident, DeliveryRecord, NormalizedSignal, PaloAltoEvidenceRecord, RunContext, SloState


class StateStore:
    def __init__(self, db: Database) -> None:
        self.db = db

    def initialize_slo(self, service: str, journey: str, mapped_slo: str, initial_value: float) -> None:
        now = utcnow().isoformat()
        slo_key = self._slo_key(service, journey, mapped_slo)
        with self.db.connect() as conn:
            existing = conn.execute("SELECT slo_key FROM slo_state WHERE slo_key = ?", (slo_key,)).fetchone()
            if existing:
                return
            conn.execute(
                """
                INSERT INTO slo_state (
                    slo_key, service, journey, mapped_slo, initial_value, current_value,
                    previous_value, state, active_incident_id, run_id, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    slo_key,
                    service,
                    journey,
                    mapped_slo,
                    initial_value,
                    initial_value,
                    initial_value,
                    "healthy",
                    None,
                    None,
                    now,
                ),
            )
            conn.execute(
                """
                INSERT INTO slo_history (
                    history_id, service, journey, mapped_slo, run_id, previous_value,
                    current_value, transition_reason, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_id("sloh"),
                    service,
                    journey,
                    mapped_slo,
                    None,
                    initial_value,
                    initial_value,
                    "startup_initialization",
                    now,
                ),
            )

    def reset_for_new_run(
        self,
        scenario_id: str,
        mode: str,
        service: str,
        journey: str,
        mapped_slo: str,
        initial_value: float,
    ) -> RunContext:
        now = utcnow()
        run_id = new_id("run")
        slo_key = self._slo_key(service, journey, mapped_slo)
        with self.db.connect() as conn:
            conn.execute("UPDATE runs SET active = 0, status = ? WHERE active = 1", ("reset",))
            conn.execute(
                "UPDATE incidents SET active = 0, archived_at = ? WHERE active = 1",
                (now.isoformat(),),
            )
            conn.execute(
                """
                UPDATE slo_state
                SET previous_value = current_value,
                    current_value = ?,
                    state = ?,
                    active_incident_id = NULL,
                    run_id = ?,
                    updated_at = ?
                WHERE slo_key = ?
                """,
                (initial_value, "healthy", run_id, now.isoformat(), slo_key),
            )
            conn.execute(
                """
                INSERT INTO slo_history (
                    history_id, service, journey, mapped_slo, run_id, previous_value,
                    current_value, transition_reason, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_id("sloh"),
                    service,
                    journey,
                    mapped_slo,
                    run_id,
                    initial_value,
                    initial_value,
                    "pre_run_reset",
                    now.isoformat(),
                ),
            )
            conn.execute(
                """
                INSERT INTO runs (
                    run_id, scenario_id, run_started_at, mode, status, active,
                    triggered_at, correlation_status, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    scenario_id,
                    now.isoformat(),
                    mode,
                    "ready",
                    1,
                    None,
                    "pending",
                    self.db.encode({}),
                ),
            )
        return RunContext(
            run_id=run_id,
            scenario_id=scenario_id,
            run_started_at=now,
            mode=mode,
            status="ready",
        )

    def get_active_run(self) -> RunContext | None:
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT run_id, scenario_id, run_started_at, mode, status
                FROM runs
                WHERE active = 1
                ORDER BY run_started_at DESC
                LIMIT 1
                """
            ).fetchone()
        if not row:
            return None
        return RunContext(
            run_id=row["run_id"],
            scenario_id=row["scenario_id"],
            run_started_at=self._to_datetime(row["run_started_at"]),
            mode=row["mode"],
            status=row["status"],
        )

    def update_run_status(
        self,
        run_id: str,
        status: str,
        correlation_status: str | None = None,
        triggered_at: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        with self.db.connect() as conn:
            current = conn.execute(
                "SELECT metadata_json, correlation_status, triggered_at FROM runs WHERE run_id = ?",
                (run_id,),
            ).fetchone()
            if not current:
                return
            merged_metadata = self.db.decode(current["metadata_json"])
            merged_metadata.update(metadata or {})
            conn.execute(
                """
                UPDATE runs
                SET status = ?,
                    correlation_status = ?,
                    triggered_at = ?,
                    metadata_json = ?
                WHERE run_id = ?
                """,
                (
                    status,
                    correlation_status or current["correlation_status"],
                    triggered_at or current["triggered_at"],
                    self.db.encode(merged_metadata),
                    run_id,
                ),
            )

    def save_signal(self, signal: NormalizedSignal) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO signals (
                    signal_id, run_id, source_tool, source_alert_id, title, severity,
                    timestamp, service, journey, component, host_or_object,
                    symptom_family, metric_type, mapped_candidate_slo,
                    validation_status, raw_payload_json, tags_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    signal.source_signal_id,
                    signal.run_id,
                    signal.source_tool,
                    signal.source_alert_id,
                    signal.title,
                    signal.severity,
                    signal.timestamp.isoformat(),
                    signal.service,
                    signal.journey,
                    signal.component,
                    signal.host_or_object,
                    signal.symptom_family,
                    signal.metric_type,
                    signal.mapped_candidate_slo,
                    signal.validation_status,
                    self.db.encode(signal.raw_payload),
                    self.db.encode(signal.tags),
                ),
            )

    def list_signals(self, run_id: str | None = None, source_tool: str | None = None) -> list[NormalizedSignal]:
        query = """
            SELECT signal_id, run_id, source_tool, source_alert_id, title, severity,
                   timestamp, service, journey, component, host_or_object,
                   symptom_family, metric_type, mapped_candidate_slo,
                   validation_status, raw_payload_json, tags_json
            FROM signals
            WHERE 1=1
        """
        params: list[Any] = []
        if run_id:
            query += " AND run_id = ?"
            params.append(run_id)
        if source_tool:
            query += " AND source_tool = ?"
            params.append(source_tool)
        query += " ORDER BY timestamp ASC"
        with self.db.connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [
            NormalizedSignal(
                source_tool=row["source_tool"],
                source_signal_id=row["signal_id"],
                source_alert_id=row["source_alert_id"],
                title=row["title"],
                severity=row["severity"],
                timestamp=self._to_datetime(row["timestamp"]),
                service=row["service"],
                journey=row["journey"],
                component=row["component"],
                host_or_object=row["host_or_object"],
                symptom_family=row["symptom_family"],
                metric_type=row["metric_type"],
                mapped_candidate_slo=row["mapped_candidate_slo"],
                run_id=row["run_id"],
                raw_payload=self.db.decode(row["raw_payload_json"]),
                tags=self.db.decode(row["tags_json"]),
                validation_status=row["validation_status"],
            )
            for row in rows
        ]

    def save_incident(self, incident: CorrelatedIncident) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO incidents (
                    incident_id, run_id, incident_type, title, service, journey,
                    mapped_slo, confidence_score, grouped_signal_count,
                    grouped_signal_ids_json, grouped_sources_json,
                    matched_features_json, reason_for_correlation,
                    source_evidence_summary, created_at, updated_at,
                    correlation_key, severity, active, archived_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
                """,
                (
                    incident.incident_id,
                    incident.run_id,
                    incident.incident_type,
                    incident.title,
                    incident.service,
                    incident.journey,
                    incident.mapped_slo,
                    incident.confidence_score,
                    incident.grouped_signal_count,
                    self.db.encode(incident.grouped_signal_ids),
                    self.db.encode(incident.grouped_sources),
                    self.db.encode(incident.matched_features),
                    incident.reason_for_correlation,
                    incident.source_evidence_summary,
                    incident.created_at.isoformat(),
                    incident.updated_at.isoformat(),
                    incident.correlation_key,
                    incident.severity,
                    1 if incident.active else 0,
                ),
            )

    def list_incidents(self, run_id: str | None = None, active_only: bool = False) -> list[CorrelatedIncident]:
        query = """
            SELECT incident_id, run_id, incident_type, title, service, journey,
                   mapped_slo, confidence_score, grouped_signal_count,
                   grouped_signal_ids_json, grouped_sources_json,
                   matched_features_json, reason_for_correlation,
                   source_evidence_summary, created_at, updated_at,
                   correlation_key, severity, active
            FROM incidents
            WHERE 1=1
        """
        params: list[Any] = []
        if run_id:
            query += " AND run_id = ?"
            params.append(run_id)
        if active_only:
            query += " AND active = 1"
        query += " ORDER BY created_at DESC"
        with self.db.connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [
            CorrelatedIncident(
                incident_id=row["incident_id"],
                run_id=row["run_id"],
                incident_type=row["incident_type"],
                title=row["title"],
                service=row["service"],
                journey=row["journey"],
                mapped_slo=row["mapped_slo"],
                confidence_score=row["confidence_score"],
                grouped_signal_count=row["grouped_signal_count"],
                grouped_signal_ids=self.db.decode(row["grouped_signal_ids_json"]),
                grouped_sources=self.db.decode(row["grouped_sources_json"]),
                matched_features=self.db.decode(row["matched_features_json"]),
                reason_for_correlation=row["reason_for_correlation"],
                source_evidence_summary=row["source_evidence_summary"],
                created_at=self._to_datetime(row["created_at"]),
                updated_at=self._to_datetime(row["updated_at"]),
                correlation_key=row["correlation_key"],
                severity=row["severity"],
                active=bool(row["active"]),
            )
            for row in rows
        ]

    def get_slo_state(self, service: str, journey: str, mapped_slo: str) -> SloState:
        slo_key = self._slo_key(service, journey, mapped_slo)
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT service, journey, mapped_slo, initial_value, current_value,
                       previous_value, state, active_incident_id, run_id, updated_at
                FROM slo_state
                WHERE slo_key = ?
                """,
                (slo_key,),
            ).fetchone()
        if not row:
            raise RuntimeError("SLO state is not initialized.")
        return SloState(
            service=row["service"],
            journey=row["journey"],
            mapped_slo=row["mapped_slo"],
            initial_value=row["initial_value"],
            current_value=row["current_value"],
            previous_value=row["previous_value"],
            state=row["state"],
            active_incident_id=row["active_incident_id"],
            run_id=row["run_id"],
            updated_at=self._to_datetime(row["updated_at"]),
        )

    def list_slo_history(self, service: str, journey: str, mapped_slo: str) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT history_id, run_id, previous_value, current_value, transition_reason, created_at
                FROM slo_history
                WHERE service = ? AND journey = ? AND mapped_slo = ?
                ORDER BY created_at ASC
                """,
                (service, journey, mapped_slo),
            ).fetchall()
        return [
            {
                "history_id": row["history_id"],
                "run_id": row["run_id"],
                "previous_value": row["previous_value"],
                "current_value": row["current_value"],
                "transition_reason": row["transition_reason"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def update_slo_state(
        self,
        service: str,
        journey: str,
        mapped_slo: str,
        current_value: float,
        state: str,
        active_incident_id: str | None,
        run_id: str | None,
        transition_reason: str,
    ) -> SloState:
        now = utcnow().isoformat()
        slo_key = self._slo_key(service, journey, mapped_slo)
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT initial_value, current_value, service, journey, mapped_slo
                FROM slo_state
                WHERE slo_key = ?
                """,
                (slo_key,),
            ).fetchone()
            if not row:
                raise RuntimeError("Cannot update missing SLO state.")
            previous_value = row["current_value"]
            conn.execute(
                """
                UPDATE slo_state
                SET previous_value = current_value,
                    current_value = ?,
                    state = ?,
                    active_incident_id = ?,
                    run_id = ?,
                    updated_at = ?
                WHERE slo_key = ?
                """,
                (current_value, state, active_incident_id, run_id, now, slo_key),
            )
            conn.execute(
                """
                INSERT INTO slo_history (
                    history_id, service, journey, mapped_slo, run_id, previous_value,
                    current_value, transition_reason, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_id("sloh"),
                    service,
                    journey,
                    mapped_slo,
                    run_id,
                    previous_value,
                    current_value,
                    transition_reason,
                    now,
                ),
            )
        return self.get_slo_state(service, journey, mapped_slo)

    def save_paloalto_evidence(self, record: PaloAltoEvidenceRecord) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO paloalto_evidence (
                    evidence_id, run_id, timestamp, service, journey, source,
                    metric_name, metric_value, unit, event_line, device_name,
                    zone_name, rule_name, app_id, destination, labels_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.evidence_id,
                    record.run_id,
                    record.timestamp.isoformat(),
                    record.service,
                    record.journey,
                    record.source,
                    record.metric_name,
                    record.metric_value,
                    record.unit,
                    record.event_line,
                    record.device_name,
                    record.zone,
                    record.rule,
                    record.app_id,
                    record.destination,
                    self.db.encode(record.labels),
                ),
            )

    def list_paloalto_evidence(self, run_id: str | None = None) -> list[PaloAltoEvidenceRecord]:
        query = """
            SELECT evidence_id, run_id, timestamp, service, journey, source,
                   metric_name, metric_value, unit, event_line, device_name,
                   zone_name, rule_name, app_id, destination, labels_json
            FROM paloalto_evidence
            WHERE 1=1
        """
        params: list[Any] = []
        if run_id:
            query += " AND run_id = ?"
            params.append(run_id)
        query += " ORDER BY timestamp ASC"
        with self.db.connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [
            PaloAltoEvidenceRecord(
                evidence_id=row["evidence_id"],
                run_id=row["run_id"],
                timestamp=self._to_datetime(row["timestamp"]),
                service=row["service"],
                journey=row["journey"],
                source=row["source"],
                metric_name=row["metric_name"],
                metric_value=row["metric_value"],
                unit=row["unit"],
                event_line=row["event_line"],
                device_name=row["device_name"],
                zone=row["zone_name"],
                rule=row["rule_name"],
                app_id=row["app_id"],
                destination=row["destination"],
                labels=self.db.decode(row["labels_json"]),
            )
            for row in rows
        ]

    def save_delivery(self, delivery: DeliveryRecord) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO deliveries (
                    delivery_id, run_id, correlation_key, target, status,
                    request_payload_json, response_payload_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    delivery.delivery_id,
                    delivery.run_id,
                    delivery.correlation_key,
                    delivery.target,
                    delivery.status,
                    self.db.encode(delivery.request_payload),
                    self.db.encode(delivery.response_payload),
                    delivery.created_at.isoformat(),
                ),
            )

    def list_deliveries(self) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT delivery_id, run_id, correlation_key, target, status,
                       request_payload_json, response_payload_json, created_at
                FROM deliveries
                ORDER BY created_at DESC
                """
            ).fetchall()
        return [
            {
                "delivery_id": row["delivery_id"],
                "run_id": row["run_id"],
                "correlation_key": row["correlation_key"],
                "target": row["target"],
                "status": row["status"],
                "request_payload": self.db.decode(row["request_payload_json"]),
                "response_payload": self.db.decode(row["response_payload_json"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def current_run_status_row(
        self,
        service: str,
        journey: str,
        mapped_slo: str,
    ) -> dict[str, Any]:
        active_run = self.get_active_run()
        slo_state = self.get_slo_state(service, journey, mapped_slo)
        incident = None
        if active_run:
            incidents = self.list_incidents(run_id=active_run.run_id, active_only=True)
            incident = incidents[0] if incidents else None
        return {
            "timestamp": utcnow().isoformat(),
            "run_id": active_run.run_id if active_run else "",
            "scenario_id": active_run.scenario_id if active_run else "",
            "run_started_at": active_run.run_started_at.isoformat() if active_run else None,
            "status": active_run.status if active_run else "idle",
            "service": service,
            "journey": journey,
            "mapped_slo": mapped_slo,
            "incident_active": 1 if incident else 0,
            "current_slo": slo_state.current_value,
            "confidence_score": incident.confidence_score if incident else 0.0,
            "correlation_key": incident.correlation_key if incident else "",
            "incident_type": incident.incident_type if incident else "",
            "severity": incident.severity if incident else "",
        }

    @staticmethod
    def _slo_key(service: str, journey: str, mapped_slo: str) -> str:
        return f"{service}|{journey}|{mapped_slo}"

    @staticmethod
    def _to_datetime(raw: str) -> Any:
        from datetime import datetime

        return datetime.fromisoformat(raw)
