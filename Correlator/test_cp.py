import requests
import json
import os
from dotenv import load_dotenv

load_dotenv()
token = os.getenv("GRAFANA_SERVICE_ACCOUNT_TOKEN")

contact_point = {
    "name": "correlator-servicenow-relay",
    "type": "webhook",
    "settings": {
        "url": "https://dev272574.service-now.com/api/global/em/jsonv2",
        "httpMethod": "POST",
        "username": "admin",
        "password": "^w8+qr7GWiUN",
        "disableResolveMessage": False,
        "message": "",
        "title": "",
        "custom_payload": """{
  "records": [
    {
      "source": "Grafana",
      "node": "MIP i-Akaun Login",
      "type": "SLO Breach",
      "resource": "Success Rate SLO",
      "severity": "1", 
      "message_key": "{{ .CommonLabels.run_id }}",
      "description": "[SLO Breach] i-Akaun Login Success Rate dropped to 80.0% (Target: >95%). Critical: 2K out of 10K transactions failed.",
      "additional_info": "{ \\"Impact\\": \\"20% of members currently failing to authenticate in i-Akaun\\", \\"Service\\": \\"MIP Login\\", \\"Dynatrace_Link\\": \\"https://qkz58401.live.dynatrace.com\\" }"
    }
  ]
}"""
    }
}

r = requests.put(
    "https://tinglm2808.grafana.net/api/v1/provisioning/contact-points/correlator-servicenow-relay", 
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    json=contact_point
)
print("PUT STATUS:", r.status_code, r.text)
if r.status_code in [404, 400, 409]:
    r = requests.post(
        "https://tinglm2808.grafana.net/api/v1/provisioning/contact-points", 
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json=contact_point
    )
    print("POST STATUS:", r.status_code, r.text)

