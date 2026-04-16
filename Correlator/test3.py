import requests
requests.post("http://127.0.0.1:8010/api/scenario/reset")
r = requests.post("http://127.0.0.1:8010/api/scenario/trigger")
print(r.json())
