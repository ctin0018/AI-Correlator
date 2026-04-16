from __future__ import annotations

from app.core.config import Settings
from app.core.utils import new_id, utcnow
from app.models.schemas import NormalizedSignal, PaloAltoEvidenceRecord, RunContext


class PaloAltoEvidenceService:
    EVENT_LINES = [
        "Session deny spike detected on login traffic path",
        "Traffic drops increased for login-related application flow",
        "TCP reset surge observed on destination app gateway",
        "Policy deny rate increased on rule_login_allow path",
        "Threat log activity increased along login service route",
        "Abnormal session disruption pattern detected for User Login journey",
    ]

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def generate_failure_evidence(self, run: RunContext) -> tuple[list[PaloAltoEvidenceRecord], NormalizedSignal]:
        timestamp = utcnow()
        records = [
            self._record(run, timestamp, "paloalto_policy_deny_rate", self.settings.paloalto_triggered_deny_rate, "count_per_min", self.EVENT_LINES[0]),
            self._record(run, timestamp, "paloalto_session_drop_count", self.settings.paloalto_triggered_drop_count, "count", self.EVENT_LINES[1]),
            self._record(run, timestamp, "paloalto_tcp_reset_count", self.settings.paloalto_triggered_reset_count, "count", self.EVENT_LINES[2]),
            self._record(run, timestamp, "paloalto_threat_log_count", self.settings.paloalto_triggered_threat_log_count, "count", self.EVENT_LINES[4]),
            self._record(run, timestamp, "paloalto_login_path_evidence_score", self.settings.paloalto_triggered_login_path_evidence_score, "score", self.EVENT_LINES[3]),
            self._record(run, timestamp, "paloalto_incident_active", 1, "flag", self.EVENT_LINES[5]),
        ]
        signal = NormalizedSignal(
            source_tool="PaloAlto",
            source_signal_id=new_id("signal-paloalto"),
            source_alert_id=new_id("paloalto-alert"),
            title=self.settings.paloalto_evidence_title or f"Traffic log deny surge: {self.settings.paloalto_rule}",
            severity="critical",
            timestamp=timestamp,
            service=self.settings.service_name,
            journey=self.settings.journey_name,
            component=self.settings.paloalto_device_name,
            host_or_object=self.settings.paloalto_destination,
            symptom_family="paloalto_failure_evidence",
            metric_type="evidence_score",
            mapped_candidate_slo=self.settings.mapped_slo_name,
            run_id=run.run_id,
            raw_payload={"records": [record.model_dump(mode="json") for record in records]},
            tags={
                "run_id": run.run_id,
                "scenario_id": run.scenario_id,
                "source": "PaloAlto",
                "rule": self.settings.paloalto_rule,
                "zone": self.settings.paloalto_zone,
            },
            validation_status="OK",
        )
        return records, signal

    def _record(
        self,
        run: RunContext,
        timestamp,
        metric_name: str,
        metric_value: float,
        unit: str,
        event_line: str,
    ) -> PaloAltoEvidenceRecord:
        return PaloAltoEvidenceRecord(
            evidence_id=new_id("paloalto"),
            run_id=run.run_id,
            timestamp=timestamp,
            service=self.settings.service_name,
            journey=self.settings.journey_name,
            source="PaloAlto",
            metric_name=metric_name,
            metric_value=metric_value,
            unit=unit,
            event_line=event_line,
            device_name=self.settings.paloalto_device_name,
            zone=self.settings.paloalto_zone,
            rule=self.settings.paloalto_rule,
            app_id=self.settings.paloalto_app_id,
            destination=self.settings.paloalto_destination,
            labels={
                "run_id": run.run_id,
                "service": self.settings.service_name,
                "journey": self.settings.journey_name,
                "device_name": self.settings.paloalto_device_name,
                "zone": self.settings.paloalto_zone,
                "rule": self.settings.paloalto_rule,
                "app_id": self.settings.paloalto_app_id,
                "destination": self.settings.paloalto_destination,
            },
        )
