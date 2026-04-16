import requests

try:
    r = requests.get('http://127.0.0.1:8010/api/slo-state')
    print("STATUS:", r.status_code)
    import json
    data = r.json()
    print("ITEMS LENGTH:", len(data.get("items", [])))
    print("ITEMS:", json.dumps(data.get("items"), indent=2))
    print("HISTORY LENGTH:", len(data.get("history", [])))
    print("HISTORY:", json.dumps(data.get("history"), indent=2))
except Exception as e:
    print(e)
