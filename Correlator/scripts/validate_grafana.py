from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.config import get_settings
from scripts.provision_grafana import GrafanaClient


def main() -> int:
    settings = get_settings()
    if not settings.grafana_base_url or not (
        settings.grafana_service_account_token or (settings.grafana_admin_user and settings.grafana_admin_password)
    ):
        print("Grafana validation skipped because credentials are missing.")
        return 0
    client = GrafanaClient(
        settings.grafana_base_url,
        token=settings.grafana_service_account_token,
        user=settings.grafana_admin_user,
        password=settings.grafana_admin_password,
    )
    dashboard = client.get_json(f"/api/dashboards/uid/{settings.grafana_dashboard_uid}")
    alert_rule = client.get_json(f"/api/v1/provisioning/alert-rules/{settings.grafana_alert_rule_uid}")
    dynatrace_ds = settings.grafana_dynatrace_datasource_uid or "dynatrace-poc"
    infinity_ds = settings.grafana_infinity_datasource_uid or "local-json-poc"

    panels = dashboard["dashboard"]["panels"]
    dynatrace_panels = [panel["title"] for panel in panels if panel["datasource"]["uid"] == dynatrace_ds]
    infinity_panels = [panel["title"] for panel in panels if panel["datasource"]["uid"] == infinity_ds]
    required_infinity_panels = {
        "Palo Alto Event Evidence",
        "Palo Alto Event Feed",
        "Login SLO Current Value",
    }
    missing_panels = sorted(required_infinity_panels - set(infinity_panels))

    print(
        json.dumps(
            {
                "dashboard_uid": dashboard["dashboard"]["uid"],
                "dynatrace_panels": dynatrace_panels,
                "infinity_panels": infinity_panels,
                "missing_required_infinity_panels": missing_panels,
                "alert_rule_uid": alert_rule["uid"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
