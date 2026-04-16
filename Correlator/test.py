import requests
import json
import os
from dotenv import load_dotenv

load_dotenv()
url = "https://tinglm2808.grafana.net/api/v1/provisioning/alert-rules/slo-breach-rule"
token = os.getenv("GRAFANA_SERVICE_ACCOUNT_TOKEN")
payload = json.load(open("grafana/alert_rule_preview.json"))

r = requests.put(url, headers={"Authorization": f"Bearer {token}"}, json=payload)
print(r.status_code)
print(r.text)
