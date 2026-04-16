from __future__ import annotations


def test_startup_initializes_slo_to_100(client):
    response = client.get("/api/slo-state")
    payload = response.json()
    assert response.status_code == 200
    assert payload["items"][0]["initial_value"] == 100
    assert payload["items"][0]["current_value"] == 100
    assert payload["items"][0]["state"] == "healthy"


def test_trigger_sets_slo_to_80_and_creates_incident(client):
    reset = client.post("/api/scenario/reset")
    assert reset.status_code == 200
    assert reset.json()["slo_state"]["current_value"] == 100

    trigger = client.post("/api/scenario/trigger")
    assert trigger.status_code == 200
    assert trigger.json()["incident_id"]

    slo = client.get("/api/slo-state").json()
    incidents = client.get("/api/correlated-incidents").json()["items"]
    signals = client.get("/api/signals").json()["items"]
    assert slo["items"][0]["current_value"] == 80
    assert len(incidents) == 1
    assert incidents[0]["incident_type"] == "correlated_slo_breach"
    paloalto_signal = next(item for item in signals if item["source_tool"] == "PaloAlto")
    assert paloalto_signal["title"] == "Traffic log deny surge: rule_login_allow"


def test_reset_restores_100_and_clears_active_incidents(client):
    client.post("/api/scenario/reset")
    client.post("/api/scenario/trigger")

    first_reset = client.post("/api/scenario/reset")
    assert first_reset.status_code == 200
    assert first_reset.json()["slo_state"]["current_value"] == 100
    assert first_reset.json()["active_incident_count"] == 0

    active_incidents = client.get("/api/correlated-incidents").json()["items"]
    current_run_signals = client.get("/api/signals").json()["items"]
    assert active_incidents == []
    assert current_run_signals == []

    second_trigger = client.post("/api/scenario/trigger").json()
    current_run_status = client.get("/api/run-status").json()["items"][0]
    assert second_trigger["current_slo"] == 80
    assert current_run_status["incident_active"] == 1
    assert current_run_status["run_id"] == second_trigger["run_id"]
