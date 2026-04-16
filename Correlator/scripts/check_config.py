from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse
import sys

import requests

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.config import get_settings


def print_section(title: str) -> None:
    print(f"\n[{title}]")


def describe_missing(label: str, values: list[str]) -> None:
    if values:
        print(f"- Missing {label}: {', '.join(values)}")
    else:
        print(f"- {label}: complete")


def grafana_reachability_warning(grafana_base_url: str, json_base_url: str) -> str | None:
    if not grafana_base_url or not json_base_url:
        return None
    grafana_host = urlparse(grafana_base_url).hostname or ""
    json_host = urlparse(json_base_url).hostname or ""
    if json_host in {"127.0.0.1", "localhost"} and grafana_host not in {"127.0.0.1", "localhost"}:
        return (
            "GRAFANA_JSON_BASE_URL points to localhost but GRAFANA_BASE_URL does not. "
            "A remote Grafana instance usually cannot reach your laptop loopback address."
        )
    return None


def plugin_check(base_url: str, token: str, plugin_id: str) -> str:
    if not base_url or not token:
        return "skipped"
    try:
        response = requests.get(
            f"{base_url.rstrip('/')}/api/plugins/{plugin_id}/settings",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
            timeout=10,
        )
    except requests.RequestException as exc:
        return f"unknown ({exc})"
    if response.status_code == 200:
        return "installed"
    if response.status_code == 404:
        return "missing"
    return f"unknown ({response.status_code})"


def main() -> int:
    settings = get_settings()

    general_missing = []
    if not settings.poc_scenario_id:
        general_missing.append("POC_SCENARIO_ID")

    dynatrace_missing = []
    if settings.live_vendor_mode:
        for key, value in {
            "DYNATRACE_BASE_URL": settings.dynatrace_base_url,
            "DYNATRACE_API_TOKEN": settings.dynatrace_api_token,
        }.items():
            if not value:
                dynatrace_missing.append(key)
        if not (
            settings.dynatrace_target_entity_selector
            or settings.dynatrace_login_service_entity
            or settings.dynatrace_login_api_entity
        ):
            dynatrace_missing.append(
                "DYNATRACE_TARGET_ENTITY_SELECTOR or DYNATRACE_LOGIN_SERVICE_ENTITY / DYNATRACE_LOGIN_API_ENTITY"
            )

    grafana_missing = []
    if settings.grafana_base_url:
        if not (settings.grafana_service_account_token or (settings.grafana_admin_user and settings.grafana_admin_password)):
            grafana_missing.append("GRAFANA_SERVICE_ACCOUNT_TOKEN or GRAFANA_ADMIN_USER / GRAFANA_ADMIN_PASSWORD")
        if not settings.grafana_json_base_url:
            grafana_missing.append("GRAFANA_JSON_BASE_URL")
    else:
        grafana_missing.append("GRAFANA_BASE_URL")

    servicenow_missing = []
    if settings.live_vendor_mode and settings.servicenow_use_direct_incident:
        for key, value in {
            "SERVICENOW_BASE_URL": settings.servicenow_base_url,
            "SERVICENOW_USERNAME": settings.servicenow_username,
            "SERVICENOW_PASSWORD": settings.servicenow_password,
            "SERVICENOW_CMDB_CI": settings.servicenow_cmdb_ci,
        }.items():
            if not value:
                servicenow_missing.append(key)

    print_section("Mode")
    print(f"- DEMO_MODE={settings.demo_mode}")
    print(f"- LIVE_VENDOR_MODE={settings.live_vendor_mode}")
    print(f"- LOCAL_GRAFANA_MODE={settings.local_grafana_mode} (compatibility flag only; Grafana is not started locally by this repo)")

    print_section("Checklist")
    describe_missing("general config", general_missing)
    describe_missing("Dynatrace live config", dynatrace_missing)
    describe_missing("Grafana config", grafana_missing)
    describe_missing("ServiceNow live config", servicenow_missing)

    print_section("Required Permissions")
    print("- Dynatrace mandatory: events.ingest, events.read")
    print("- Dynatrace optional: problems.read")
    print("- Grafana mandatory: datasource write/read, dashboard write/read, folder write/read, alerting provisioning write/read")
    print("- ServiceNow mandatory: create records on /api/now/table/incident and access to required fields such as cmdb_ci")

    print_section("Grafana Plugin Checks")
    if settings.grafana_base_url and settings.grafana_service_account_token:
        print(f"- grafana-dynatrace-datasource: {plugin_check(settings.grafana_base_url, settings.grafana_service_account_token, 'grafana-dynatrace-datasource')}")
        print(f"- yesoreyeram-infinity-datasource: {plugin_check(settings.grafana_base_url, settings.grafana_service_account_token, 'yesoreyeram-infinity-datasource')}")
    else:
        print("- Plugin checks skipped because Grafana service account token is not configured.")

    print_section("Warnings")
    warning = grafana_reachability_warning(settings.grafana_base_url, settings.grafana_json_base_url)
    if warning:
        print(f"- {warning}")
    else:
        print("- No obvious Grafana-to-local-JSON reachability issue detected from URL shape alone.")
    if settings.grafana_provision_datasources and not settings.grafana_dynatrace_datasource_uid:
        print("- Datasource provisioning is enabled. Grafana must have the Dynatrace plugin installed and licensed if required by your edition.")
    if settings.demo_mode and not settings.dynatrace_base_url:
        print("- Demo mode can run with simulated Dynatrace signals even when live Dynatrace config is incomplete.")

    if settings.live_vendor_mode and (general_missing or dynatrace_missing or grafana_missing or servicenow_missing):
        print("\nLive mode is enabled but mandatory live configuration is incomplete.")
        return 1

    print("\nConfig check completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
