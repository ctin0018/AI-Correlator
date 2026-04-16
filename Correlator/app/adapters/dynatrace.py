from __future__ import annotations

import logging
import time
from datetime import UTC, datetime
from typing import Any

import requests

from app.core.config import Settings
from app.core.utils import new_id
from app.models.schemas import NormalizedSignal, RunContext

LOGGER = logging.getLogger(__name__)


class DynatraceAdapter:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.timeout = settings.app_request_timeout_seconds

    def trigger_response_time_degradation(self, run: RunContext) -> tuple[dict[str, Any], NormalizedSignal]:
        payload = self._build_event_payload(
            title=self.settings.dynatrace_response_time_title,
            event_type="PERFORMANCE_EVENT",
            symptom_family="response_time_degradation",
            component="login-api",
            run=run,
        )
        response = self._ingest_event(payload, run.run_id)
        signal = self._validated_signal_from_result(
            run=run,
            ingest_response=response,
            fallback_title=payload["title"],
            component="login-api",
            symptom_family="response_time_degradation",
            metric_type="response_time",
        )
        return response, signal

    def trigger_failure_rate_increase(self, run: RunContext) -> tuple[dict[str, Any], NormalizedSignal]:
        payload = self._build_event_payload(
            title=self.settings.dynatrace_failure_rate_title,
            event_type="ERROR_EVENT",
            symptom_family="failure_rate_increase",
            component="auth-service",
            run=run,
        )
        response = self._ingest_event(payload, run.run_id)
        signal = self._validated_signal_from_result(
            run=run,
            ingest_response=response,
            fallback_title=payload["title"],
            component="auth-service",
            symptom_family="failure_rate_increase",
            metric_type="failure_rate",
        )
        return response, signal

    def validate_event_ingested(self, correlation_id: str, run: RunContext, expected_title: str | None = None) -> dict[str, Any]:
        if self._use_demo_mode():
            return {
                "correlation_id": correlation_id,
                "status": "OK",
                "events": [
                    {
                        "eventId": new_id("dt-event"),
                        "correlationId": correlation_id,
                        "title": f"Demo validated event for {run.run_id}",
                        "properties": {
                            "run_id": run.run_id,
                            "scenario_id": run.scenario_id,
                        },
                    }
                ],
            }

        detailed_events: list[dict[str, Any]] = []
        for attempt in range(1, self.settings.max_retry_attempts + 3):
            events = self._request(
                "GET",
                "/api/v2/events",
                params={"from": run.run_started_at.isoformat(), "entitySelector": self._entity_selector()},
            )
            detailed_events = []
            for item in events.get("events", []):
                properties = self._event_properties_to_dict(item.get("properties"))
                if properties.get("run_id") != run.run_id:
                    continue
                title_matches = item.get("title") == expected_title if expected_title else item.get("title", "").startswith(f"[{run.run_id}]")
                if item.get("correlationId") == correlation_id or title_matches:
                    enriched = dict(item)
                    enriched["properties"] = properties
                    detailed_events.append(enriched)
            if detailed_events:
                break
            time.sleep(self.settings.retry_backoff_seconds)
        return {
            "correlation_id": correlation_id,
            "status": "OK" if detailed_events else "MISSING",
            "events": detailed_events,
        }

    def fetch_recent_events_or_problems(self, run: RunContext) -> dict[str, Any]:
        if self._use_demo_mode():
            return {
                "events": [],
                "problems": [],
                "mode": "demo",
            }
        result = self._request(
            "GET",
            "/api/v2/events",
            params={"from": run.run_started_at.isoformat(), "entitySelector": self._entity_selector()},
        )
        payload: dict[str, Any] = {"events": result.get("events", []), "problems": [], "mode": "live"}
        if self.settings.dynatrace_validate_problems:
            try:
                problems = self._request(
                    "GET",
                    "/api/v2/problems",
                    params={"from": run.run_started_at.isoformat()},
                )
                payload["problems"] = problems.get("problems", [])
            except RuntimeError as exc:
                payload["problems_error"] = str(exc)
        return payload

    def _validated_signal_from_result(
        self,
        run: RunContext,
        ingest_response: dict[str, Any],
        fallback_title: str,
        component: str,
        symptom_family: str,
        metric_type: str,
    ) -> NormalizedSignal:
        correlation_id = ingest_response["eventIngestResults"][0]["correlationId"]
        validation = self.validate_event_ingested(correlation_id, run, expected_title=fallback_title)
        event = validation["events"][0] if validation["events"] else {}
        properties = event.get("properties", {}) if isinstance(event, dict) else {}
        title = event.get("title", fallback_title) if isinstance(event, dict) else fallback_title
        event_id = event.get("eventId") if isinstance(event, dict) else None
        return NormalizedSignal(
            source_tool="Dynatrace",
            source_signal_id=event_id or new_id("signal-dt"),
            source_alert_id=event_id or correlation_id,
            title=title,
            severity="critical",
            timestamp=self._parse_event_time(event.get("startTime"), run.run_started_at),
            service=self.settings.service_name,
            journey=self.settings.journey_name,
            component=component,
            host_or_object=properties.get("dt.entity.name", component),
            symptom_family=symptom_family,
            metric_type=metric_type,
            mapped_candidate_slo=self.settings.mapped_slo_name,
            run_id=run.run_id,
            raw_payload={"ingest_response": ingest_response, "validation": validation},
            tags={
                "run_id": run.run_id,
                "scenario_id": run.scenario_id,
                "correlation_id": correlation_id,
                "mode": "demo" if self._use_demo_mode() else "live",
            },
            validation_status=validation["status"],
        )

    def _build_event_payload(
        self,
        title: str,
        event_type: str,
        symptom_family: str,
        component: str,
        run: RunContext,
    ) -> dict[str, Any]:
        return {
            "title": title,
            "eventType": event_type,
            "startTime": int(run.run_started_at.timestamp() * 1000),
            "timeout": 15,
            "entitySelector": self._entity_selector(),
            "properties": {
                "run_id": run.run_id,
                "scenario_id": run.scenario_id,
                "service": self.settings.service_name,
                "journey": self.settings.journey_name,
                "mapped_slo": self.settings.mapped_slo_name,
                "symptom_family": symptom_family,
                "component": component,
                "correlator_mode": "live" if self.settings.live_vendor_mode else "demo",
                "dt.event.source": "local-correlator-poc",
            },
        }

    def _ingest_event(self, payload: dict[str, Any], run_id: str) -> dict[str, Any]:
        if self._use_demo_mode():
            LOGGER.info("Simulating Dynatrace event ingest for run %s: %s", run_id, payload["title"])
            return {
                "reportCount": 1,
                "eventIngestResults": [{"correlationId": new_id("dtcorr"), "status": "OK"}],
                "mode": "demo",
                "payload": payload,
            }
        return self._request("POST", "/api/v2/events/ingest", json=payload)

    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        url = f"{self.settings.dynatrace_base_url.rstrip('/')}{path}"
        headers = {"Authorization": f"Api-Token {self.settings.dynatrace_api_token}"}
        last_error: Exception | None = None
        for attempt in range(1, self.settings.max_retry_attempts + 1):
            try:
                response = requests.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=params,
                    json=json,
                    timeout=self.timeout,
                    verify=self.settings.dynatrace_verify_tls,
                )
                response.raise_for_status()
                return response.json()
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                LOGGER.warning("Dynatrace request attempt %s failed for %s: %s", attempt, path, exc)
                if attempt == self.settings.max_retry_attempts:
                    break
                time.sleep(self.settings.retry_backoff_seconds * attempt)
        raise RuntimeError(f"Dynatrace request failed for {path}") from last_error

    def _entity_selector(self) -> str:
        if self.settings.dynatrace_target_entity_selector:
            return self.settings.dynatrace_target_entity_selector
        entities = [value for value in [self.settings.dynatrace_login_service_entity, self.settings.dynatrace_login_api_entity] if value]
        if entities:
            quoted = ",".join(f'"{item}"' for item in entities)
            return f"entityId({quoted})"
        return 'type("SERVICE")'

    def _use_demo_mode(self) -> bool:
        return not (
            self.settings.live_vendor_mode
            and self.settings.dynatrace_base_url
            and self.settings.dynatrace_api_token
        )

    @staticmethod
    def _parse_event_time(value: Any, fallback: datetime) -> datetime:
        if value is None:
            return fallback
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value / 1000, tz=UTC)
        if isinstance(value, str):
            try:
                parsed = datetime.fromisoformat(value)
                if parsed.tzinfo is None:
                    return parsed.replace(tzinfo=UTC)
                return parsed.astimezone(UTC)
            except ValueError:
                return fallback
        return fallback

    @staticmethod
    def _event_properties_to_dict(raw_properties: Any) -> dict[str, Any]:
        if isinstance(raw_properties, dict):
            return raw_properties
        if isinstance(raw_properties, list):
            normalized: dict[str, Any] = {}
            for item in raw_properties:
                if isinstance(item, dict) and "key" in item:
                    normalized[item["key"]] = item.get("value")
            return normalized
        return {}
