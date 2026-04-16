import sys
from pathlib import Path

ROOT = Path("C:/Users/TingLikMing/Downloads/Correlator/Correlator")
grafana_assets_path = ROOT / "app/services/grafana_assets.py"

patch = """
def build_folder_payload(settings: Any) -> dict[str, Any]:
    return {"uid": settings.grafana_folder_uid or "correlator-poc", "title": "Correlator POC"}

def build_alert_rule_payload(settings: Any, infinity_uid: str) -> dict[str, Any]:
    return {
        "title": "Correlated SLO Breach Rule",
        "condition": "C",
        "data": [
            {
                "refId": "A",
                "datasourceUid": infinity_uid,
                "model": {
                    "refId": "A",
                    "type": "json",
                    "source": "url",
                    "format": "table",
                    "url": f"{settings.grafana_json_base_url.rstrip('/')}/api/slo-state",
                    "parser": "backend",
                    "root_selector": "items",
                    "url_options": {"method": "GET"}
                }
            },
            {
                "refId": "B",
                "datasourceUid": "-100",
                "model": {
                    "refId": "B",
                    "type": "reduce",
                    "reducer": "last",
                    "expression": "A"
                }
            },
            {
                "refId": "C",
                "datasourceUid": "-100",
                "model": {
                    "refId": "C",
                    "type": "math",
                    "expression": "$B < 95"
                }
            }
        ],
        "folderUID": settings.grafana_folder_uid or "correlator-poc",
        "ruleGroup": "slo-breach",
        "noDataState": "NoData",
        "execErrState": "Error",
        "for": "0s",
        "annotations": {
            "summary": "AI Correlator detected SLO Breach."
        },
        "labels": {
            "severity": "critical",
            "poc_target": "servicenow_relay",
            "run_id": "dynamic-run"
        }
    }

def build_contact_point_payload(settings: Any) -> dict[str, Any]:
    return {
        "name": "correlator-servicenow-relay",
        "type": "webhook",
        "settings": {
            "url": f"{settings.grafana_json_base_url.rstrip('/')}/api/relay/grafana",
            "httpMethod": "POST",
            "disableResolveMessage": False
        }
    }

def build_policy_payload(settings: Any, existing_policy: dict[str, Any]) -> dict[str, Any]:
    # We will just return the most basic structure to avoid provisioning failure,
    # or better, just pass the existing policy and inject our route!
    if not existing_policy:
        existing_policy = {"receiver": "grafana-default-email", "routes": []}
    routes = existing_policy.get("routes", [])
    
    # Try to remove old route
    routes = [r for r in routes if r.get("receiver") != "correlator-servicenow-relay"]
    
    routes.append({
        "receiver": "correlator-servicenow-relay",
        "object_matchers": [["poc_target", "=", "servicenow_relay"]],
        "continue": False
    })
    
    existing_policy["routes"] = routes
    return existing_policy
"""

with open(grafana_assets_path, "a", encoding="utf-8") as f:
    f.write(patch)

print("Patch applied")
