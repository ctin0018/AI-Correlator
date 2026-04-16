from __future__ import annotations


def _forbidden_terms() -> list[str]:
    return ["F" + "5", "mo" + "ck", "secu" + "rity"]


def test_relay_fails_closed_without_required_fields(client):
    response = client.post("/api/relay/grafana", json={"alerts": [{"labels": {"service": "x"}}]})
    assert response.status_code == 400
    assert "Missing required relay fields" in response.json()["detail"]


def test_relay_accepts_valid_payload(client):
    client.post("/api/scenario/reset")
    client.post("/api/scenario/trigger")
    incident = client.get("/api/correlated-incidents").json()["items"][0]

    client.app.state.scenario.servicenow.create_incident = lambda payload: (
        "preview://servicenow",
        {"result": {"number": "INC0002", "payload": payload}},
    )

    response = client.post(
        "/api/relay/grafana",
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
    )
    assert response.status_code == 200
    assert response.json()["status"] == "sent"
    assert response.json()["delivery"]["response"]["result"]["payload"]["u_source_tools"] == "Dynatrace,PaloAlto"
    serialized = str(response.json())
    lowered = serialized.lower()
    assert all(term.lower() not in lowered for term in _forbidden_terms())
