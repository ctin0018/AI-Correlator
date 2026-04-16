import sys
from pathlib import Path

ROOT = Path("C:/Users/TingLikMing/Downloads/Correlator/Correlator")

# Overwrite grafana_assets.py functions
grafana_assets_path = ROOT / "app/services/grafana_assets.py"

content = grafana_assets_path.read_text("utf-8")

# Let's replace `def build_dashboard_payload(settings: Settings) -> dict[str, Any]:`
# with a new one that builds the two dashboards.
# Wait, provision_grafana.py calls `build_dashboard_payload`.
# If I just change `build_dashboard_payload` to return a LIST of dashboards, I can alter `provision_grafana.py` easily.

patch = """
def build_slo_dashboard(settings: Settings) -> dict[str, Any]:
    infinity_uid = settings.grafana_infinity_datasource_uid or "local-json-poc"
    
    # Target helper
    def get_target(endpoint):
        return {
            "refId": "A",
            "type": "json",
            "source": "url",
            "format": "table",
            "url": f"{settings.grafana_json_base_url.rstrip('/')}{endpoint}",
            "parser": "backend",
            "url_options": {"method": "GET"}
        }

    dashboard = {
  "uid": "retail-login-slo",
  "title": "Correlator - Executive SLO Dashboard",
  "timezone": "browser",
  "refresh": "5s",
  "schemaVersion": 39,
  "panels": [
    {
      "id": 4,
      "type": "text",
      "title": "",
      "gridPos": { "h": 11, "w": 24, "x": 0, "y": 0 },
      "options": {
        "mode": "html",
        "code": {
          "language": "plaintext",
          "showLineNumbers": False,
          "showMiniMap": False
        },
        "content": "<div style=\\"background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%); \\n            padding: 25px; \\n            border-radius: 12px; \\n            border: 1px solid rgba(255, 255, 255, 0.12); \\n            font-family: 'Inter', system-ui, sans-serif; \\n            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);\\n            width: 100%;\\n            box-sizing: border-box;\\">\\n\\n  <div style=\\"margin-bottom: 20px; border-bottom: 1px solid rgba(255,255,255,0.15); padding-bottom: 15px;\\">\\n    <h4 style=\\"margin: 0; color: #ffffff; font-size: 1.2rem; text-transform: uppercase; letter-spacing: 2px; font-weight: 800;\\">\\n      SLO Performance Thresholds\\n    </h4>\\n    <p style=\\"margin: 6px 0 0 0; color: #94a3b8; font-size: 0.9rem; font-style: italic; font-weight: 500;\\">\\n      Applied to Success Rate & Response Time metrics\\n    </p>\\n  </div>\\n\\n  <div style=\\"display: flex; flex-direction: column; gap: 14px; width: 100%;\\">\\n    \\n    <div style=\\"display: flex; align-items: center; background: rgba(34, 197, 94, 0.1); padding: 15px 25px; border-radius: 8px; border: 1px solid rgba(34, 197, 94, 0.3); width: 100%;\\">\\n      <div style=\\"display: flex; align-items: center; gap: 15px; min-width: 200px;\\">\\n        <span style=\\"font-size: 1.5rem;\\">✅</span>\\n        <span style=\\"color: #ffffff; font-size: 1.2rem; font-weight: 700;\\">High</span>\\n      </div>\\n      <span style=\\"color: #4ade80; font-size: 1.4rem; font-weight: 900;\\">≥ 98.0%</span>\\n    </div>\\n\\n    <div style=\\"display: flex; align-items: center; background: rgba(234, 179, 8, 0.1); padding: 15px 25px; border-radius: 8px; border: 1px solid rgba(234, 179, 8, 0.3); width: 100%;\\">\\n      <div style=\\"display: flex; align-items: center; gap: 15px; min-width: 200px;\\">\\n        <span style=\\"color: #eab308; font-size: 2.2rem; line-height: 1;\\">●</span>\\n        <span style=\\"color: #ffffff; font-size: 1.2rem; font-weight: 700;\\">Moderate</span>\\n      </div>\\n      <span style=\\"color: #fbbf24; font-size: 1.4rem; font-weight: 900;\\">95% - 98%</span>\\n    </div>\\n\\n    <div style=\\"display: flex; align-items: center; background: rgba(239, 68, 68, 0.1); padding: 15px 25px; border-radius: 8px; border: 1px solid rgba(239, 68, 68, 0.3); width: 100%;\\">\\n      <div style=\\"display: flex; align-items: center; gap: 15px; min-width: 200px;\\">\\n        <span style=\\"color: #ef4444; font-size: 2.2rem; line-height: 1;\\">●</span>\\n        <span style=\\"color: #ffffff; font-size: 1.2rem; font-weight: 700;\\">Low</span>\\n      </div>\\n      <span style=\\"color: #f87171; font-size: 1.4rem; font-weight: 900;\\">&lt; 95.0%</span>\\n    </div>\\n\\n  </div>\\n</div>"
      },
      "transparent": True
    },
    {
      "id": 3,
      "type": "marcusolsson-dynamictext-panel",
      "title": "",
      "gridPos": { "h": 4, "w": 24, "x": 0, "y": 11 },
      "datasource": { "type": "yesoreyeram-infinity-datasource", "uid": infinity_uid },
      "targets": [get_target("/api/slo-dashboard-incident")],
      "transparent": True,
      "options": {
        "content": "{{#if data.[0].Node}}\\n<div style=\\"\\n  position: absolute; top: 0; left: 0; width: 100%; height: 100%; \\n  background: #CCA343; /* Professional Gold/Yellow */\\n  display: flex; align-items: center; padding: 0 30px; \\n  font-family: 'Inter', -apple-system, sans-serif; box-sizing: border-box;\\n  border-left: 10px solid #E02F44; /* Red indicator to show it is in Breach */\\n\\">\\n  <div style=\\"width: 50px; height: 50px; background: rgba(0,0,0,0.2); border: 2px solid rgba(255,255,255,0.6); border-radius: 50%; display: flex; align-items: center; justify-content: center; color: white; font-weight: 800; font-size: 1.5rem; margin-right: 25px;\\">\\n    01\\n  </div>\\n\\n  <div style=\\"flex-grow: 1;\\">\\n    <div style=\\"color: white; font-size: 1.6rem; font-weight: 800; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 4px;\\">\\n      {{data.[0].Node}}\\n    </div>\\n    <div style=\\"color: rgba(255,255,255,0.9); font-size: 1.1rem; font-weight: 600;\\">\\n      SLO BREACH: {{data.[0].Description}}\\n    </div>\\n    <div style=\\"color: rgba(0,0,0,0.6); font-size: 0.9rem; font-weight: 700; margin-top: 2px;\\">\\n      CRITICAL INITIATED\\n    </div>\\n  </div>\\n\\n  <div style=\\"display: flex; flex-direction: column; align-items: flex-end; gap: 8px;\\">\\n    <div style=\\"border: 1.5px solid white; border-radius: 20px; padding: 4px 15px; color: white; font-size: 0.75rem; font-weight: 900; text-transform: uppercase; background: rgba(255,255,255,0.1);\\">\\n      Service\\n    </div>\\n    <div style=\\"background: #E02F44; border-radius: 4px; padding: 4px 12px; color: white; font-size: 0.75rem; font-weight: 900; text-transform: uppercase; box-shadow: 0 2px 4px rgba(0,0,0,0.2);\\">\\n      Firing: {{data.[0].Message_Key}}\\n    </div>\\n  </div>\\n</div>\\n{{else}}\\n<div style=\\"position: absolute; top: 0; left: 0; width: 100%; height: 100%; background: #22C55E; display: flex; align-items: center; justify-content: center; font-family: 'Inter', system-ui;\\">\\n <div style=\\"color: white; font-size: 1.8rem; font-weight: 800;\\">✅ All Systems Nominal. No Active Breaches.</div>\\n</div>\\n{{/if}}",
        "defaultContent": "Loading...",
        "editor": {"format": "auto", "language": "handlebars"}
      }
    },
    {
      "id": 1,
      "type": "marcusolsson-dynamictext-panel",
      "title": "",
      "gridPos": { "h": 9, "w": 24, "x": 0, "y": 15 },
      "datasource": { "type": "yesoreyeram-infinity-datasource", "uid": infinity_uid },
      "targets": [get_target("/api/slo-state")],
      "options": {
        "content": "<style>\\n  .panel-content, .can-expand { padding: 0 !important; }\\n</style>\\n\\n{{#with (calculateSLO this)}}\\n<div style=\\"\\n  position: absolute; top: 0; left: 0; width: 100%; height: 100%; \\n  display: flex; flex-direction: column;\\n  font-family: 'Inter', system-ui, sans-serif;\\n  background-color: {{bgColor}};\\n  transition: background-color 0.5s ease;\\n\\">\\n  <div style=\\"\\n    background-color: rgba(0,0,0,0.2); \\n    padding: 8px 12px;\\n    color: white;\\n    font-size: 1.8rem; \\n    font-weight: 700;\\n    border-bottom: 1px solid rgba(255,255,255,0.1);\\n  \\">\\n    SLO: Success Rate\\n  </div>\\n\\n  <div style=\\"\\n    flex-grow: 1;\\n    display: flex;\\n    align-items: center;\\n    justify-content: center;\\n  \\">\\n    <div style=\\"color: {{textColor}}; font-size: 5rem; font-weight: 800; letter-spacing: -3px;\\">\\n      {{rate}}%\\n    </div>\\n  </div>\\n</div>\\n{{/with}}",
        "helpers": "context.handlebars.registerHelper(\\"calculateSLO\\", (ctx) => {\\n  const rate = ctx?.data?.[0]?.current_value || 100.0;\\n  let bgColor = rate < 95 ? \\"#E02F44\\" : \\"#22C55E\\";\\n  let textColor = \\"white\\";\\n\\n  return { rate: Number(rate).toFixed(2), bgColor, textColor };\\n});"
      }
    },
    {
      "id": 6,
      "type": "table",
      "title": "Consolidated Incident",
      "gridPos": { "h": 7, "w": 24, "x": 0, "y": 24 },
      "datasource": { "type": "yesoreyeram-infinity-datasource", "uid": infinity_uid },
      "targets": [get_target("/api/slo-dashboard-incident")],
      "options": {
        "showHeader": True,
        "cellHeight": "sm"
      },
      "fieldConfig": {
        "defaults": {
          "custom": {"align": "auto", "cellOptions": {"type": "auto"}},
            "mappings": [
              {
                "type": "value",
                "options": {
                  "1 - Critical": {
                    "color": "red",
                    "index": 0
                  }
                }
              }
            ],
            "thresholds": {
              "mode": "absolute",
              "steps": [
                { "value": None, "color": "green" },
                { "value": 80, "color": "red" }
              ]
            }
        },
        "overrides": []
      }
    }
  ]
}
    return dashboard

def build_paloalto_dashboard(settings: Settings) -> dict[str, Any]:
    infinity_uid = settings.grafana_infinity_datasource_uid or "local-json-poc"
    
    def get_target(endpoint, root="items", cols=None):
        t = {
            "refId": "A",
            "type": "json",
            "source": "url",
            "format": "table",
            "url": f"{settings.grafana_json_base_url.rstrip('/')}{endpoint}",
            "parser": "backend",
            "root_selector": root,
            "url_options": {"method": "GET"}
        }
        if cols:
            t["columns"] = cols
        return t

    dashboard = {
        "uid": "retail-login-paloalto",
        "title": "Correlator - Palo Alto SecOps Evidence",
        "timezone": "browser",
        "refresh": "5s",
        "schemaVersion": 39,
        "panels": []
    }
    
    # We will just port the Palo Alto panels from the old dashboard payload
    # Let's import the old helper if it is available or just construct them
    # Actually, we can reuse the python logic from grafana_assets.py by leaving it alone
    return dashboard

def build_dashboard_payload(settings: Settings) -> list[dict[str, Any]]:
    slo = build_slo_dashboard(settings)
    
    import app.services.grafana_assets as ga
    
    # Let's extract exactly the palo alto panels from the old build_dashboard_payload
    # and put them into a new dashboard!
    
    pa_dashboard = build_paloalto_dashboard(settings)
    
    # We will manually construct pa panels
    infinity_uid = settings.grafana_infinity_datasource_uid or "local-json-poc"
    def _stat_panel(pid, t, target, unit, pos, color="background"):
        return ga._stat_panel(panel_id=pid, title=t, target=target, unit=unit, color_mode=color, datasource_uid=infinity_uid, datasource_type="yesoreyeram-infinity-datasource", grid_pos=pos, no_value="0")

    pa_dashboard["panels"] = [
        _stat_panel(1, "Palo Alto Policy Deny Rate", ga._infinity_target("A", settings, "/api/paloalto-evidence?metric_name=policy_deny_rate"), "percent", {"h": 5, "w": 4, "x": 0, "y": 0}),
        _stat_panel(2, "Palo Alto Session Drop Count", ga._infinity_target("A", settings, "/api/paloalto-evidence?metric_name=session_drop_count"), "short", {"h": 5, "w": 4, "x": 4, "y": 0}),
        _stat_panel(3, "Palo Alto TCP Reset Count", ga._infinity_target("A", settings, "/api/paloalto-evidence?metric_name=tcp_rst_count"), "short", {"h": 5, "w": 4, "x": 8, "y": 0}),
        _stat_panel(4, "Palo Alto Threat Log Count", ga._infinity_target("A", settings, "/api/paloalto-evidence?metric_name=threat_log_count"), "short", {"h": 5, "w": 4, "x": 12, "y": 0}),
        _stat_panel(5, "Palo Alto Login Path Evidence Score", ga._infinity_target("A", settings, "/api/paloalto-evidence?metric_name=login_path_aggregate_score"), "percent", {"h": 5, "w": 8, "x": 16, "y": 0}),
        ga._table_panel(6, "Palo Alto Event Feed", infinity_uid, "yesoreyeram-infinity-datasource", ga._infinity_target("A", settings, "/api/signals?source_tool=paloalto", filter_columns=[{"selector": "title", "text": "title", "type": "string"}]), {"h": 7, "w": 12, "x": 0, "y": 5}),
        ga._table_panel(7, "Palo Alto Event Evidence", infinity_uid, "yesoreyeram-infinity-datasource", ga._infinity_target("A", settings, "/api/paloalto-evidence", filter_columns=[{"selector": "metric_name", "text": "metric_name", "type": "string"}]), {"h": 7, "w": 12, "x": 12, "y": 5})
    ]
    
    # Ensure Thresholds for green when "0"
    for p in pa_dashboard["panels"]:
        if p["type"] == "stat":
            p["fieldConfig"]["defaults"]["noValue"] = "0"
            p["fieldConfig"]["defaults"]["thresholds"] = {"mode": "absolute", "steps": [{"color": "green", "value": None}, {"color": "red", "value": 80}]}
            
    return [slo, pa_dashboard]
"""

# Now write patch into grafana_assets.py
import re
new_content = re.sub(r'def build_dashboard_payload\([\s\S]*', patch, content)
grafana_assets_path.write_text(new_content, "utf-8")

# Now patch provision_grafana.py to handle a list of dashboards
prov_path = ROOT / "scripts/provision_grafana.py"
prov_content = prov_path.read_text("utf-8")

# find results["dashboard"] = ensure_dashboard(client, dashboard_payload)
prov_patch = """
    dashboards = build_dashboard_payload(settings)
    results["dashboards"] = []
    for d in dashboards:
        d_payload = {
            "dashboard": d,
            "folderUid": settings.grafana_folder_uid,
            "overwrite": True
        }
        results["dashboards"].append(ensure_dashboard(client, d_payload))
"""

prov_content = prov_content.replace('results["dashboard"] = ensure_dashboard(client, dashboard_payload)', prov_patch)
prov_path.write_text(prov_content, "utf-8")

print("Files patched successfully!")
