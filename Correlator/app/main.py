from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request

from app.adapters.dynatrace import DynatraceAdapter
from app.adapters.servicenow import ServiceNowAdapter
from app.core.config import Settings, get_settings
from app.core.database import Database
from app.core.logging_config import configure_logging
from app.core.utils import new_id, utcnow
from app.models.schemas import DeliveryRecord
from app.services.correlation import CorrelationEngine
from app.services.paloalto_evidence import PaloAltoEvidenceService
from app.services.scenario import ScenarioService
from app.services.state_store import StateStore

LOGGER = logging.getLogger(__name__)


def build_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()
    configure_logging(app_settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db = Database(app_settings.sqlite_path)
        store = StateStore(db)
        scenario = ScenarioService(
            settings=app_settings,
            store=store,
            dynatrace=DynatraceAdapter(app_settings),
            paloalto_evidence=PaloAltoEvidenceService(app_settings),
            correlator=CorrelationEngine(app_settings),
            servicenow=ServiceNowAdapter(app_settings),
        )
        scenario.initialize()
        app.state.settings = app_settings
        app.state.store = store
        app.state.scenario = scenario
        yield

    app = FastAPI(
        title="AI-assisted Correlator POC",
        version="1.0.0",
        lifespan=lifespan,
    )
    _register_routes(app)
    return app


def _register_routes(app: FastAPI) -> None:
    @app.get("/health")
    def health(request: Request) -> dict[str, Any]:
        settings: Settings = request.app.state.settings
        store: StateStore = request.app.state.store
        slo_state = store.get_slo_state(settings.service_name, settings.journey_name, settings.mapped_slo_name)
        active_run = store.get_active_run()
        return {
            "status": "ok",
            "time": utcnow().isoformat(),
            "demo_mode": settings.demo_mode,
            "live_vendor_mode": settings.live_vendor_mode,
            "dynatrace_configured": bool(settings.dynatrace_base_url and settings.dynatrace_api_token),
            "grafana_configured": bool(settings.grafana_base_url and (settings.grafana_service_account_token or (settings.grafana_admin_user and settings.grafana_admin_password))),
            "servicenow_configured": bool(settings.servicenow_base_url and settings.servicenow_username and settings.servicenow_password),
            "active_run_id": active_run.run_id if active_run else None,
            "current_slo": slo_state.current_value,
        }

    @app.post("/api/scenario/reset")
    def scenario_reset(request: Request) -> dict[str, Any]:
        scenario: ScenarioService = request.app.state.scenario
        result = scenario.reset()
        return result

    @app.post("/api/scenario/trigger")
    def scenario_trigger(request: Request) -> dict[str, Any]:
        scenario: ScenarioService = request.app.state.scenario
        result = scenario.trigger()
        return result.model_dump(mode="json")

    @app.get("/api/paloalto-evidence")
    def paloalto_evidence(request: Request, run_id: str | None = None, metric_name: str | None = None) -> dict[str, Any]:
        settings: Settings = request.app.state.settings
        store: StateStore = request.app.state.store
        active_run = store.get_active_run()
        selected_run_id = run_id or (active_run.run_id if active_run else None)
        evidence = store.list_paloalto_evidence(selected_run_id)
        if metric_name:
            evidence = [item for item in evidence if item.metric_name == metric_name]
        items = [item.model_dump(mode="json") for item in evidence]
        if not items:
            items = [{
                "evidence_id": "none",
                "metric_name": "All Systems behave normally",
                "metric_value": 0,
                "created_at": utcnow().isoformat(),
            }]

        return {
            "items": items,
            "section_title": "Palo Alto Event Feed",
            "run_id": selected_run_id,
            "service": settings.service_name,
            "journey": settings.journey_name,
        }

    @app.get("/api/correlated-incidents")
    def correlated_incidents(request: Request, run_id: str | None = None, active_only: bool = True) -> dict[str, Any]:
        store: StateStore = request.app.state.store
        active_run = store.get_active_run()
        selected_run_id = run_id or (active_run.run_id if active_run else None)
        incidents = store.list_incidents(selected_run_id, active_only=active_only)
        items = [item.model_dump(mode="json") | {"incident_active": 1 if item.active else 0} for item in incidents]
        return {
            "items": items,
            "run_id": selected_run_id,
        }

    @app.get("/api/slo-dashboard-incident")
    def slo_dashboard_incident(request: Request) -> dict[str, Any]:
        store: StateStore = request.app.state.store
        active_run = store.get_active_run()
        if not active_run:
            # FIX: Return placeholder row so Grafana table never shows "No data"
            return {
                "items": [{
                    "Node": "All Systems",
                    "Severity": "0 - Normal",
                    "Message_Key": "-",
                    "Description": "No active incidents. All SLOs within threshold.",
                }]
            }
        incidents = store.list_incidents(active_run.run_id, active_only=True)
        if not incidents:
            return {
                "items": [{
                    "Node": "All Systems",
                    "Severity": "0 - Normal",
                    "Message_Key": "-",
                    "Description": "No active incidents. All SLOs within threshold.",
                }]
            }
        items = []
        for incident in incidents:
            # FIX: confidence_score may be None, guard against it
            confidence = incident.confidence_score or 0
            items.append({
                "Node": f"I-Akaun",
                "Severity": "1 - Critical" if confidence > 0 else "0 - Normal",
                "Message_Key": incident.correlation_key,
                "Description": incident.title,
            })
        return {"items": items}
    
    @app.get("/api/slo-state")
    def slo_state(request: Request) -> dict[str, Any]:
        settings: Settings = request.app.state.settings
        store: StateStore = request.app.state.store
        state = store.get_slo_state(settings.service_name, settings.journey_name, settings.mapped_slo_name)
        # FIX: Return ONLY the single current state item, not history.
        # Returning multiple rows caused Grafana alert rule duplicate label error
        # because all history rows share identical label sets.
        return {
            "items": [state.model_dump(mode="json")],
        }

    @app.get("/api/run-status")
    def run_status(request: Request) -> dict[str, Any]:
        settings: Settings = request.app.state.settings
        store: StateStore = request.app.state.store
        return {
            "items": [
                store.current_run_status_row(
                    settings.service_name,
                    settings.journey_name,
                    settings.mapped_slo_name,
                )
            ]
        }

    @app.post("/api/relay/grafana")
    def relay_grafana(request: Request, payload: dict[str, Any]) -> dict[str, Any]:
        settings: Settings = request.app.state.settings
        store: StateStore = request.app.state.store
        scenario: ScenarioService = request.app.state.scenario
        labels, annotations = _extract_grafana_labels_annotations(payload)
        required = {
            "correlation_key": labels.get("correlation_key") or annotations.get("correlation_key"),
            "run_id": labels.get("run_id") or annotations.get("run_id"),
            "incident_type": labels.get("incident_type") or annotations.get("incident_type"),
            "mapped_slo": labels.get("mapped_slo") or annotations.get("mapped_slo"),
        }
        missing = [key for key, value in required.items() if not value]
        if missing:
            raise HTTPException(status_code=400, detail=f"Missing required relay fields: {', '.join(missing)}")

        incidents = store.list_incidents(run_id=required["run_id"], active_only=False)
        incident = next((item for item in incidents if item.correlation_key == required["correlation_key"]), None)
        if not incident:
            raise HTTPException(status_code=404, detail="No incident found for provided run_id and correlation_key")

        incident_payload = incident.model_dump(mode="json")
        delivery = scenario.deliver_to_servicenow(payload, incident_payload)
        return {
            "status": "sent",
            "delivery": delivery,
            "service": settings.service_name,
        }

    @app.post("/api/servicenow-preview/incident")
    def servicenow_preview_incident(request: Request, payload: dict[str, Any]) -> dict[str, Any]:
        store: StateStore = request.app.state.store
        delivery_id = new_id("preview-snow")
        store.save_delivery(
            DeliveryRecord(
                delivery_id=delivery_id,
                run_id=None,
                correlation_key=payload.get("u_dedup_key", ""),
                target="local-servicenow-preview",
                status="received",
                request_payload=payload,
                response_payload={},
                created_at=utcnow(),
            )
        )
        return {
            "result": {
                "sys_id": new_id("snow"),
                "number": "INC0001",
                "state": "new",
                "short_description": payload.get("short_description"),
            },
            "delivery_id": delivery_id,
        }

    @app.get("/api/signals")
    def list_signals(request: Request, run_id: str | None = None, source_tool: str | None = None) -> dict[str, Any]:
        store: StateStore = request.app.state.store
        active_run = store.get_active_run()
        selected_run_id = run_id or (active_run.run_id if active_run else None)
        signals = store.list_signals(selected_run_id, source_tool=source_tool)
        return {"items": [signal.model_dump(mode="json") for signal in signals]}


def _extract_grafana_labels_annotations(payload: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    common_labels = payload.get("commonLabels", {}) or payload.get("labels", {}) or {}
    common_annotations = payload.get("commonAnnotations", {}) or payload.get("annotations", {}) or {}
    alerts = payload.get("alerts", []) or []
    if alerts:
        alert_labels = alerts[0].get("labels", {}) or {}
        alert_annotations = alerts[0].get("annotations", {}) or {}
        labels = {**common_labels, **alert_labels}
        annotations = {**common_annotations, **alert_annotations}
        return labels, annotations
    return common_labels, common_annotations


app = build_app()
