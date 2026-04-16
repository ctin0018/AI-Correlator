import requests
r = requests.get('http://127.0.0.1:8010/api/slo-dashboard-incident')
print(r.status_code, r.text)
r = requests.get('http://127.0.0.1:8010/api/paloalto-evidence')
print(r.status_code, r.text)
