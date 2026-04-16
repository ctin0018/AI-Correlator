from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from app.adapters.dynatrace import DynatraceAdapter
from app.adapters.servicenow import ServiceNowAdapter
from app.core.config import Settings
from app.core.utils import new_id, utcnow
from app.models.schemas import DeliveryRecord, ScenarioTriggerResult
from app.services.correlation import CorrelationEngine
from app.services.paloalto_evidence import PaloAltoEvidenceService
from app.services.state_store import StateStore

LOGGER = logging.getLogger(__name__)


@dataclass
class ScenarioService:
    settings: Settings
    store: StateStore
    dynatrace: DynatraceAdapter
    paloalto_evidence: PaloAltoEvidenceService
    correlator: CorrelationEngine
    servicenow: ServiceNowAdapter

    def initialize(self) -> None:
        self.store.initialize_slo(
            service=self.settings.service_name,
            journey=self.settings.journey_name,
            mapped_slo=self.settings.mapped_slo_name,
            initial_value=self.settings.initial_slo_value,
        )

    def reset(self) -> dict[str, Any]:
        mode = "live" if self.settings.live_vendor_mode else "demo"
        run = self.store.reset_for_new_run(
            scenario_id=self.settings.poc_scenario_id,
            mode=mode,
            service=self.settings.service_name,
            journey=self.settings.journey_name,
            mapped_slo=self.settings.mapped_slo_name,
            initial_value=self.settings.initial_slo_value,
        )
        incidents = self.store.list_incidents(run_id=run.run_id, active_only=True)
        slo_state = self.store.get_slo_state(
            self.settings.service_name,
            self.settings.journey_name,
            self.settings.mapped_slo_name,
        )
        return {
            "run": run.model_dump(mode="json"),
            "active_incident_count": len(incidents),
            "slo_state": slo_state.model_dump(mode="json"),
        }

    def trigger(self) -> ScenarioTriggerResult:
        run = self.store.get_active_run()
        if not run:
            reset_result = self.reset()
            run = self.store.get_active_run()
            LOGGER.info("Created run during trigger: %s", reset_result["run"]["run_id"])
        assert run is not None

        self.store.update_run_status(
            run.run_id,
            status="triggering",
            triggered_at=utcnow().isoformat(),
        )

        response_time_response, response_time_signal = self.dynatrace.trigger_response_time_degradation(run)
        failure_rate_response, failure_rate_signal = self.dynatrace.trigger_failure_rate_increase(run)
        self.store.save_signal(response_time_signal)
        self.store.save_signal(failure_rate_signal)

        paloalto_records, paloalto_signal = self.paloalto_evidence.generate_failure_evidence(run)
        for record in paloalto_records:
            self.store.save_paloalto_evidence(record)
        self.store.save_signal(paloalto_signal)

        incident = self.correlator.correlate(
            self.store.list_signals(run_id=run.run_id)
        )
        correlation_key = None
        incident_id = None
        current_slo = float(self.settings.initial_slo_value)

        if incident:
            self.store.save_incident(incident)
            self.store.update_slo_state(
                service=self.settings.service_name,
                journey=self.settings.journey_name,
                mapped_slo=self.settings.mapped_slo_name,
                current_value=self.settings.breached_slo_value,
                state="breached",
                active_incident_id=incident.incident_id,
                run_id=run.run_id,
                transition_reason="correlated_breach_detected",
            )
            incident_id = incident.incident_id
            correlation_key = incident.correlation_key
            current_slo = float(self.settings.breached_slo_value)
            self.store.update_run_status(
                run.run_id,
                status="completed",
                correlation_status="breach_active",
                metadata={
                    "dynatrace_trigger_results": [response_time_response, failure_rate_response],
                    "incident_id": incident.incident_id,
                    "correlation_key": incident.correlation_key,
                },
            )
        else:
            self.store.update_run_status(
                run.run_id,
                status="completed",
                correlation_status="no_breach",
                metadata={
                    "dynatrace_trigger_results": [response_time_response, failure_rate_response],
                },
            )

        return ScenarioTriggerResult(
            run_id=run.run_id,
            scenario_id=run.scenario_id,
            triggered_at=utcnow(),
            dynatrace_signal_ids=[response_time_signal.source_signal_id, failure_rate_signal.source_signal_id],
            paloalto_evidence_ids=[record.evidence_id for record in paloalto_records],
            incident_id=incident_id,
            current_slo=current_slo,
            correlation_key=correlation_key,
        )

    def build_servicenow_payload(self, incident: dict[str, Any]) -> dict[str, Any]:
        confidence = incident.get("confidence_score", self.settings.correlation_min_confidence)
        grouped_signal_ids = incident.get("grouped_signal_ids", [])
        grouped_sources = incident.get("grouped_sources", [])
        return {
            "records": [
                {
                    "source": "Grafana",
                    "node": "MIP i-Akaun Login",
                    "type": "SLO Breach",
                    "resource": "Success Rate SLO",
                    "severity": "1", 
                    "message_key": incident.get("correlation_key", "UNKNOWN_ALERT_ID"),
                    "description": "[SLO Breach] i-Akaun Login Success Rate dropped to 80.0% (Target: >95%). Critical: 2K out of 10K transactions failed.",
                    "additional_info": '{ "Impact": "20% of members currently failing to authenticate in i-Akaun", "Service": "MIP Login", "Dynatrace_Link": "https://qkz58401.live.dynatrace.com" }'
                }
            ]
        }

    def deliver_to_servicenow(self, relay_payload: dict[str, Any], incident: dict[str, Any]) -> dict[str, Any]:
        transformed = self.build_servicenow_payload(incident)
        target, response = self.servicenow.create_incident(transformed)
        delivery = DeliveryRecord(
            delivery_id=new_id("delivery"),
            run_id=incident["run_id"],
            correlation_key=incident["correlation_key"],
            target=target,
            status="sent",
            request_payload={"relay_payload": relay_payload, "servicenow_payload": transformed},
            response_payload=response,
            created_at=utcnow(),
        )
        self.store.save_delivery(delivery)
        return {
            "delivery_id": delivery.delivery_id,
            "target": target,
            "response": response,
        }
