with open("app/services/grafana_assets.py", "r", encoding="utf-8") as f:
    t = f.read()
t = t.replace("data.[0].Node", "Node")
t = t.replace("data.[0].Description", "Description")
t = t.replace("data.[0].Message_Key", "Message_Key")
with open("app/services/grafana_assets.py", "w", encoding="utf-8") as f:
    f.write(t)
