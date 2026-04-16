from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.config import get_settings
from app.services.grafana_assets import (
    build_alert_rule_payload,
    build_contact_point_payload,
    build_dashboard_payload,
    build_dynatrace_datasource_payload,
    build_folder_payload,
    build_infinity_datasource_payload,
    build_policy_payload,
)


class GrafanaClient:
    def __init__(self, base_url: str, token: str = "", user: str = "", password: str = "") -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.user = user
        self.password = password

    def request(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        headers = kwargs.pop("headers", {})
        headers.setdefault("Accept", "application/json")
        if "json" in kwargs:
            headers.setdefault("Content-Type", "application/json")
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
            auth = None
        else:
            auth = (self.user, self.password)
        response = requests.request(
            method,
            f"{self.base_url}{path}",
            headers=headers,
            auth=auth,
            timeout=20,
            **kwargs,
        )
        return response

    def get_json(self, path: str) -> dict[str, Any]:
        response = self.request("GET", path)
        response.raise_for_status()
        return response.json()


def ensure_folder(client: GrafanaClient, payload: dict[str, Any]) -> dict[str, Any]:
    response = client.request("GET", f"/api/folders/{payload['uid']}")
    if response.status_code == 200:
        return response.json()
    response = client.request("POST", "/api/folders", json=payload)
    response.raise_for_status()
    return response.json()


def ensure_datasource(client: GrafanaClient, payload: dict[str, Any]) -> dict[str, Any]:
    response = client.request("GET", f"/api/datasources/uid/{payload['uid']}")
    if response.status_code == 200:
        update = client.request("PUT", f"/api/datasources/uid/{payload['uid']}", json=payload)
        update.raise_for_status()
        return update.json()
    created = client.request("POST", "/api/datasources", json=payload)
    created.raise_for_status()
    return created.json()


def ensure_dashboard(client: GrafanaClient, payload: dict[str, Any]) -> dict[str, Any]:
    response = client.request("POST", "/api/dashboards/db", json=payload)
    response.raise_for_status()
    return response.json()


def ensure_contact_point(client: GrafanaClient, payload: dict[str, Any]) -> dict[str, Any]:
    existing = client.request("GET", f"/api/v1/provisioning/contact-points/{payload['uid']}")
    headers = {"X-Disable-Provenance": "true"}
    if existing.status_code == 200:
        updated = client.request(
            "PUT",
            f"/api/v1/provisioning/contact-points/{payload['uid']}",
            json=payload,
            headers=headers,
        )
        updated.raise_for_status()
        return updated.json()
    created = client.request(
        "POST",
        "/api/v1/provisioning/contact-points",
        json=payload,
        headers=headers,
    )
    created.raise_for_status()
    return created.json()


def ensure_policy(client: GrafanaClient, payload: dict[str, Any]) -> dict[str, Any]:
    response = client.request(
        "PUT",
        "/api/v1/provisioning/policies",
        json=payload,
        headers={"X-Disable-Provenance": "true"},
    )
    response.raise_for_status()
    return response.json()


def ensure_alert_rule(client: GrafanaClient, payload: dict[str, Any]) -> dict[str, Any]:
    headers = {"X-Disable-Provenance": "true"}
    existing = client.request("GET", f"/api/v1/provisioning/alert-rules/{payload['uid']}")
    if existing.status_code == 200:
        updated = client.request(
            "PUT",
            f"/api/v1/provisioning/alert-rules/{payload['uid']}",
            json=payload,
            headers=headers,
        )
        updated.raise_for_status()
        return updated.json()
    created = client.request(
        "POST",
        "/api/v1/provisioning/alert-rules",
        json=payload,
        headers=headers,
    )
    created.raise_for_status()
    return created.json()


def plugin_status(client: GrafanaClient, plugin_id: str) -> dict[str, Any]:
    response = client.request("GET", f"/api/plugins/{plugin_id}/settings")
    if response.status_code == 404:
        return {"installed": False, "plugin_id": plugin_id}
    response.raise_for_status()
    payload = response.json()
    payload["installed"] = True
    return payload


def main() -> int:
    settings = get_settings()
    if not settings.grafana_base_url or not (
        settings.grafana_service_account_token or (settings.grafana_admin_user and settings.grafana_admin_password)
    ):
        print("Grafana credentials are missing. Set GRAFANA_BASE_URL and either GRAFANA_SERVICE_ACCOUNT_TOKEN or admin credentials.")
        return 1

    client = GrafanaClient(
        settings.grafana_base_url,
        token=settings.grafana_service_account_token,
        user=settings.grafana_admin_user,
        password=settings.grafana_admin_password,
    )
    results: dict[str, Any] = {}
    results["plugins"] = {
        "dynatrace": plugin_status(client, "grafana-dynatrace-datasource"),
        "infinity": plugin_status(client, "yesoreyeram-infinity-datasource"),
    }
    results["folder"] = ensure_folder(client, build_folder_payload(settings))

    dynatrace_uid = settings.grafana_dynatrace_datasource_uid or "dynatrace-poc"
    infinity_uid = settings.grafana_infinity_datasource_uid or "local-json-poc"

    if settings.grafana_provision_datasources:
        results["dynatrace_datasource"] = ensure_datasource(client, build_dynatrace_datasource_payload(settings))
        results["infinity_datasource"] = ensure_datasource(client, build_infinity_datasource_payload(settings))
        dynatrace_uid = build_dynatrace_datasource_payload(settings)["uid"]
        infinity_uid = build_infinity_datasource_payload(settings)["uid"]

    alert_rule_payload = build_alert_rule_payload(settings, infinity_uid)
    (ROOT / "grafana" / "alert_rule_preview.json").write_text(json.dumps(alert_rule_payload, indent=2), encoding="utf-8")
    
    dashboards = build_dashboard_payload(settings)
    results["dashboards"] = []
    for d in dashboards:
        d_payload = {
            "dashboard": d,
            "folderUid": settings.grafana_folder_uid,
            "overwrite": True
        }
        results["dashboards"].append(ensure_dashboard(client, d_payload))

    try:
        results["contact_point"] = ensure_contact_point(client, build_contact_point_payload(settings))
    except Exception as e:
        results["contact_point_error"] = str(e)
        print(f"Skipping contact point due to error: {e}")

    try:
        existing_policy = client.get_json("/api/v1/provisioning/policies")
        results["policy"] = ensure_policy(client, build_policy_payload(settings, existing_policy))
    except Exception as e:
        results["policy_error"] = str(e)
        print(f"Skipping policy due to error: {e}")

    results["alert_rule"] = ensure_alert_rule(client, alert_rule_payload)

    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
