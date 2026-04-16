from __future__ import annotations

from app.services.grafana_assets import build_alert_rule_payload, build_dashboard_payload


def _forbidden_terms() -> list[str]:
    return ["F" + "5", "mo" + "ck", "secu" + "rity"]


def test_dashboard_uses_only_dynatrace_and_infinity(settings):
    payload = build_dashboard_payload(settings, "dynatrace-poc", "local-json-poc")
    panels = payload["dashboard"]["panels"]
    datasource_types = {panel["datasource"]["type"] for panel in panels}
    panel_titles = {panel["title"] for panel in panels}
    assert datasource_types == {"grafana-dynatrace-datasource", "yesoreyeram-infinity-datasource"}
    assert "Palo Alto Event Evidence" in panel_titles
    assert "Palo Alto Event Feed" in panel_titles
    assert all("prometheus" not in str(panel).lower() for panel in panels)
    serialized = str(payload)
    assert all(term not in serialized for term in _forbidden_terms())


def test_alert_rule_targets_local_json_only(settings):
    payload = build_alert_rule_payload(settings, "local-json-poc")
    datasource_uids = {item["datasourceUid"] for item in payload["data"]}
    assert "local-json-poc" in datasource_uids
    assert "__expr__" in datasource_uids
    assert "prometheus" not in str(payload).lower()
