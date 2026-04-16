from __future__ import annotations


def _forbidden_terms() -> list[str]:
    return ["F" + "5", "mo" + "ck", "secu" + "rity"]


EXPECTED_EVENT_LINES = {
    "Session deny spike detected on login traffic path",
    "Traffic drops increased for login-related application flow",
    "TCP reset surge observed on destination app gateway",
    "Policy deny rate increased on rule_login_allow path",
    "Threat log activity increased along login service route",
    "Abnormal session disruption pattern detected for User Login journey",
}


def test_run_status_contains_alerting_identifiers(client):
    client.post("/api/scenario/reset")
    client.post("/api/scenario/trigger")
    payload = client.get("/api/run-status").json()["items"][0]
    assert payload["run_id"]
    assert payload["correlation_key"]
    assert payload["incident_type"] == "correlated_slo_breach"
    assert payload["mapped_slo"] == "Login Success Rate"
    assert payload["current_slo"] == 80


def test_paloalto_evidence_endpoint_uses_updated_wording(client):
    client.post("/api/scenario/reset")
    client.post("/api/scenario/trigger")
    payload = client.get("/api/paloalto-evidence").json()
    serialized = str(payload)
    observed_lines = {item["event_line"] for item in payload["items"]}
    assert payload["section_title"] == "Palo Alto Event Feed"
    assert any(item["metric_name"] == "paloalto_policy_deny_rate" for item in payload["items"])
    assert EXPECTED_EVENT_LINES.issubset(observed_lines)
    lowered = serialized.lower()
    assert all(term.lower() not in lowered for term in _forbidden_terms())
