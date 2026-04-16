from __future__ import annotations

import json
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.config import get_settings


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


EXPECTED_EVENT_LINES = [
    "Session deny spike detected on login traffic path",
    "Traffic drops increased for login-related application flow",
    "TCP reset surge observed on destination app gateway",
    "Policy deny rate increased on rule_login_allow path",
    "Threat log activity increased along login service route",
    "Abnormal session disruption pattern detected for User Login journey",
]


def main() -> int:
    settings = get_settings()
    base_url = settings.app_base_url.rstrip("/")

    reset_before = requests.post(f"{base_url}/api/scenario/reset", timeout=15).json()
    require(reset_before["slo_state"]["current_value"] == settings.initial_slo_value, "Expected SLO to reset to 100 before trigger")
    require(reset_before["active_incident_count"] == 0, "Expected no active correlated incidents after reset")

    trigger = requests.post(f"{base_url}/api/scenario/trigger", timeout=20).json()
    run_status = requests.get(f"{base_url}/api/run-status", timeout=15).json()["items"][0]
    slo_state = requests.get(f"{base_url}/api/slo-state", timeout=15).json()
    incidents = requests.get(f"{base_url}/api/correlated-incidents", timeout=15).json()["items"]
    paloalto = requests.get(f"{base_url}/api/paloalto-evidence", timeout=15).json()["items"]

    require(bool(trigger["run_id"]), "Trigger did not return a run_id")
    require(run_status["run_id"] == trigger["run_id"], "Run status does not match the triggered run_id")
    require(len(incidents) == 1, "Expected exactly one active correlated incident")
    require(slo_state["items"][0]["current_value"] == settings.breached_slo_value, "Expected current SLO to be 80 after correlation")
    require(any(item["metric_name"] == "paloalto_policy_deny_rate" for item in paloalto), "Palo Alto policy deny rate evidence is missing")
    require(any(item["metric_name"] == "paloalto_session_drop_count" for item in paloalto), "Palo Alto session drop count evidence is missing")
    observed_lines = {item["event_line"] for item in paloalto}
    require(all(line in observed_lines for line in EXPECTED_EVENT_LINES), "Expected Palo Alto event feed lines are incomplete")

    incident = incidents[0]
    relay_ok = requests.post(
        f"{base_url}/api/relay/grafana",
        json={
            "alerts": [
                {
                    "labels": {
                        "run_id": incident["run_id"],
                        "correlation_key": incident["correlation_key"],
                        "incident_type": incident["incident_type"],
                        "mapped_slo": incident["mapped_slo"],
                    }
                }
            ]
        },
        timeout=15,
    )
    require(relay_ok.status_code == 200, "Expected relay to accept a valid consolidated alert payload")

    relay_fail = requests.post(
        f"{base_url}/api/relay/grafana",
        json={"alerts": [{"labels": {"correlation_key": incident["correlation_key"]}}]},
        timeout=15,
    )
    require(relay_fail.status_code == 400, "Expected relay to fail closed when run_id is missing")

    reset_after = requests.post(f"{base_url}/api/scenario/reset", timeout=15).json()
    require(reset_after["slo_state"]["current_value"] == settings.initial_slo_value, "Expected SLO to reset to 100 for the next run")

    print(
        json.dumps(
            {
                "reset_before": reset_before,
                "trigger": trigger,
                "run_status": run_status,
                "incident_count": len(incidents),
                "current_slo": slo_state["items"][0]["current_value"],
                "paloalto_event_count": len(paloalto),
                "relay_delivery": relay_ok.json(),
                "reset_after": reset_after,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
