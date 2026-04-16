import requests
import json
import os
from dotenv import load_dotenv

load_dotenv()
token = os.getenv("GRAFANA_SERVICE_ACCOUNT_TOKEN")

r = requests.get(
    "https://tinglm2808.grafana.net/api/v1/provisioning/alert-rules", 
    headers={"Authorization": f"Bearer {token}"}
)
for rules in r.json():
    title = rules.get("title", "")
    if title == "Correlated Login SLO Breach":
        uid = rules["uid"]
        dr = requests.delete(
            f"https://tinglm2808.grafana.net/api/v1/provisioning/alert-rules/{uid}",
            headers={"Authorization": f"Bearer {token}"}
        )
        print(f"Deleted old rule {uid}", dr.status_code)
