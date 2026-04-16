from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from app.core.config import Settings


def build_folder_payload(settings: Any) -> dict[str, Any]:
    return {
        "uid": settings.grafana_folder_uid or "correlator-poc",
        "title": "EPF i-Akaun Login"  # ← change to whatever you need
    }

def build_dynatrace_datasource_payload(settings: Settings) -> dict[str, Any]:
    payload = {
        "name": "Dynatrace-API",
        "uid": settings.grafana_dynatrace_datasource_uid or "dynatrace-poc",
        "type": "yesoreyeram-infinity-datasource",
        "access": "proxy",
        "url": settings.dynatrace_base_url.rstrip("/"),
        "isDefault": True,
        "jsonData": {
            "datasource_mode": "basic",
            "httpHeaderName1": "Authorization",
        },
        "secureJsonData": {
            "httpHeaderValue1": f"Api-Token {settings.dynatrace_api_token}"
        }
    }
    return payload


def build_infinity_datasource_payload(settings: Settings) -> dict[str, Any]:
    parsed = urlparse(settings.grafana_json_base_url)
    allowed_host = parsed.netloc or settings.grafana_json_base_url
    return {
        "name": "Local-Correlator-JSON",
        "uid": settings.grafana_infinity_datasource_uid or "local-json-poc",
        "type": "yesoreyeram-infinity-datasource",
        "access": "proxy",
        "url": settings.grafana_json_base_url.rstrip("/"),
        "jsonData": {
            "allowedHosts": [
                settings.grafana_json_base_url.rstrip("/"),
                "192.168.0.8",
                "127.0.0.1",
                "localhost"
            ],
            "auth_method": "none",
            "datasource_mode": "basic",
            "httpHeaderName1": "ngrok-skip-browser-warning"
        },
        "secureJsonData": {
            "httpHeaderValue1": "any-value"
        }
    }



def build_slo_dashboard(settings: Settings) -> dict[str, Any]:
    infinity_uid  = settings.grafana_infinity_datasource_uid or "local-json-poc"
    base_url      = settings.grafana_json_base_url.rstrip("/")
    testdata_uid  = getattr(settings, "grafana_testdata_datasource_uid", None) or "bfi91snrxb5z4c"

    slo_columns = [
        {"selector": "current_value", "text": "current_value", "type": "number"},
        {"selector": "mapped_slo",    "text": "mapped_slo",    "type": "string"},
        {"selector": "state",         "text": "state",         "type": "string"},
        {"selector": "run_id",        "text": "run_id",        "type": "string"},
        {"selector": "updated_at",    "text": "updated_at",    "type": "time"},
    ]

    incident_columns = [
        {"selector": "Node",        "text": "Node",        "type": "string"},
        {"selector": "Severity",    "text": "Severity",    "type": "string"},
        {"selector": "Message_Key", "text": "Message_Key", "type": "string"},
        {"selector": "Description", "text": "Description", "type": "string"},
    ]

    # ── Static categories: (label, subtitle, sr_noval, x_offset) ──
    STATIC_CATEGORIES = [
        ("BDS", "Branch Delivery System",      "99.5%", 6),
        ("MIP", "Member Interactive Portal",   "99.2%", 12),
        ("EIP", "Employer Interactive Portal", "99.4%", 18),
    ]

    def _cat_header(pid: int, label: str, subtitle: str, x: int) -> dict[str, Any]:
        return {
            "id": pid,
            "type": "text",
            "title": "",
            "transparent": True,
            "gridPos": {"x": x, "y": 7, "w": 6, "h": 2},
            "options": {
                "mode": "html",
                "code": {"language": "plaintext", "showLineNumbers": False, "showMiniMap": False},
                "content": (
                    f"<div style=\"height:100%; display:flex; align-items:center; "
                    f"padding: 0 14px; border-left: 3px solid #6366f1; "
                    f"font-family: 'Inter', system-ui, sans-serif;\">"
                    f"<div>"
                    f"<div style=\"color:#ffffff; font-size:0.9rem; font-weight:700; "
                    f"text-transform:uppercase; letter-spacing:1px;\">{label}</div>"
                    f"<div style=\"color:#94a3b8; font-size:0.75rem; margin-top:2px;\">{subtitle}</div>"
                    f"</div></div>"
                ),
            },
            "fieldConfig": {"defaults": {}, "overrides": []},
        }

    def _static_stat(pid: int, title: str, no_value: str, x: int, y: int) -> dict[str, Any]:
        return {
            "id": pid,
            "type": "stat",
            "title": title,
            "description": "Static SLO baseline.",
            "links": [],
            "gridPos": {"x": x, "y": y, "w": 6, "h": 5},
            "datasource": {"type": "grafana-testdata-datasource", "uid": testdata_uid},
            "targets": [{
                "refId": "A",
                "datasource": {"type": "grafana-testdata-datasource", "uid": testdata_uid},
                "scenarioId": "csv_file",
            }],
            "options": {
                "reduceOptions": {"values": False, "calcs": ["lastNotNull"], "fields": ""},
                "orientation": "auto",
                "textMode": "auto",
                "wideLayout": True,
                "colorMode": "background",
                "graphMode": "none",
                "justifyMode": "auto",
                "showPercentChange": False,
                "percentChangeColorMode": "standard",
            },
            "fieldConfig": {
                "defaults": {
                    "unit": "percent",
                    "min": 0,
                    "max": 100,
                    "noValue": no_value,
                    "color": {"mode": "thresholds"},
                    "thresholds": {
                        "mode": "absolute",
                        "steps": [
                            {"value": None, "color": "green"},
                            {"value": 100,  "color": "green"},
                        ],
                    },
                },
                "overrides": [],
            },
        }

    panels: list[dict[str, Any]] = []

    # ── Panel 1: SLO Performance Thresholds ─────────────────────────────────
    panels.append({
        "id": 1,
        "type": "text",
        "title": "",
        "description": "",
        "transparent": True,
        "gridPos": {"x": 0, "y": 0, "w": 24, "h": 7},
        "options": {
            "mode": "html",
            "code": {"language": "plaintext", "showLineNumbers": False, "showMiniMap": False},
            "content": (
                "<div style=\"background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%); "
                "padding: 16px; border-radius: 12px; border: 1px solid rgba(255, 255, 255, 0.12); "
                "font-family: 'Inter', system-ui, sans-serif; box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5); "
                "width: 100%; box-sizing: border-box;\">"
                "<div style=\"margin-bottom: 12px; border-bottom: 1px solid rgba(255,255,255,0.15); padding-bottom: 10px;\">"
                "<h4 style=\"margin: 0; color: #ffffff; font-size: 1rem; text-transform: uppercase; "
                "letter-spacing: 2px; font-weight: 800;\">SLO Performance Thresholds</h4>"
                "<p style=\"margin: 4px 0 0 0; color: #94a3b8; font-size: 0.82rem; font-style: italic; font-weight: 500;\">"
                "Applied to Success Rate metrics across all EPF applications</p></div>"
                "<div style=\"display: flex; flex-direction: column; gap: 8px; width: 100%;\">"
                "<div style=\"display: flex; align-items: center; background: rgba(34,197,94,0.1); "
                "padding: 10px 18px; border-radius: 8px; border: 1px solid rgba(34,197,94,0.3); width: 100%;\">"
                "<div style=\"display: flex; align-items: center; gap: 15px; min-width: 200px;\">"
                "<span style=\"font-size: 1.2rem;\">✅</span>"
                "<span style=\"color: #ffffff; font-size: 1rem; font-weight: 700;\">High</span></div>"
                "<span style=\"color: #4ade80; font-size: 1.2rem; font-weight: 900;\">≥ 98.0%</span></div>"
                "<div style=\"display: flex; align-items: center; background: rgba(234,179,8,0.1); "
                "padding: 10px 18px; border-radius: 8px; border: 1px solid rgba(234,179,8,0.3); width: 100%;\">"
                "<div style=\"display: flex; align-items: center; gap: 15px; min-width: 200px;\">"
                "<span style=\"color: #eab308; font-size: 1.6rem; line-height: 1;\">●</span>"
                "<span style=\"color: #ffffff; font-size: 1rem; font-weight: 700;\">Moderate</span></div>"
                "<span style=\"color: #fbbf24; font-size: 1.2rem; font-weight: 900;\">95% - 98%</span></div>"
                "<div style=\"display: flex; align-items: center; background: rgba(239,68,68,0.1); "
                "padding: 10px 18px; border-radius: 8px; border: 1px solid rgba(239,68,68,0.3); width: 100%;\">"
                "<div style=\"display: flex; align-items: center; gap: 15px; min-width: 200px;\">"
                "<span style=\"color: #ef4444; font-size: 1.6rem; line-height: 1;\">●</span>"
                "<span style=\"color: #ffffff; font-size: 1rem; font-weight: 700;\">Low</span></div>"
                "<span style=\"color: #f87171; font-size: 1.2rem; font-weight: 900;\">&lt; 95.0%</span></div>"
                "</div></div>"
            ),
        },
        "fieldConfig": {"defaults": {}, "overrides": []},
    })

    # ── Panel 2: i-Akaun category header ────────────────────────────────────
    panels.append({
        "id": 2,
        "type": "text",
        "title": "",
        "transparent": True,
        "gridPos": {"x": 0, "y": 7, "w": 6, "h": 2},
        "options": {
            "mode": "html",
            "code": {"language": "plaintext", "showLineNumbers": False, "showMiniMap": False},
            "content": (
                "<div style=\"height:100%; display:flex; align-items:center; "
                "padding: 0 14px; border-left: 3px solid #6366f1; "
                "font-family: 'Inter', system-ui, sans-serif;\">"
                "<div>"
                "<div style=\"color:#ffffff; font-size:0.9rem; font-weight:700; "
                "text-transform:uppercase; letter-spacing:1px;\">i-Akaun</div>"
                "<div style=\"color:#94a3b8; font-size:0.75rem; margin-top:2px;\">EPF Member App</div>"
                "</div></div>"
            ),
        },
        "fieldConfig": {"defaults": {}, "overrides": []},
    })

    # ── Panel 3: i-Akaun Success Rate — LIVE ────────────────────────────────
    panels.append({
        "id": 3,
        "type": "stat",
        "title": "SLO: Success Rate",
        "description": "Live i-Akaun SLO from local JSON state.",
        "links": [],
        "gridPos": {"x": 0, "y": 9, "w": 6, "h": 5},
        "datasource": {"type": "yesoreyeram-infinity-datasource", "uid": infinity_uid},
        "targets": [{
            "refId": "A",
            "type": "json",
            "source": "url",
            "format": "table",
            "url": f"{base_url}/api/slo-state",
            "parser": "backend",
            "root_selector": "items",
            "columns": slo_columns,
            "url_options": {"method": "GET"},
        }],
        "options": {
            "reduceOptions": {"values": False, "calcs": ["lastNotNull"], "fields": ""},
            "orientation": "auto",
            "textMode": "auto",
            "wideLayout": True,
            "colorMode": "background",
            "graphMode": "none",
            "justifyMode": "auto",
            "showPercentChange": False,
            "percentChangeColorMode": "standard",
        },
        "fieldConfig": {
            "defaults": {
                "unit": "percent",
                "min": 0,
                "max": 100,
                "color": {"mode": "thresholds"},
                "thresholds": {
                    "mode": "absolute",
                    "steps": [
                        {"value": None, "color": "red"},
                        {"value": 95,   "color": "yellow"},
                        {"value": 98,   "color": "green"},
                    ],
                },
            },
            "overrides": [],
        },
    })

    # ── BDS / MIP / EIP headers + static SR tile ────────────────────────────
    pid = 10
    for label, subtitle, sr_val, x in STATIC_CATEGORIES:
        panels.append(_cat_header(pid=pid, label=label, subtitle=subtitle, x=x))
        pid += 1
        panels.append(_static_stat(pid=pid, title="SLO: Success Rate",
                                   no_value=sr_val, x=x, y=9))
        pid += 1

    # ── Panel 20: Consolidated Incident table ───────────────────────────────
    panels.append({
        "id": 20,
        "type": "table",
        "title": "Consolidated Incident",
        "description": "",
        "gridPos": {"x": 0, "y": 14, "w": 24, "h": 7},
        "datasource": {"type": "yesoreyeram-infinity-datasource", "uid": infinity_uid},
        "targets": [{
            "refId": "A",
            "type": "json",
            "source": "url",
            "format": "table",
            "url": f"{base_url}/api/slo-dashboard-incident",
            "parser": "backend",
            "root_selector": "items",
            "columns": incident_columns,
            "filters": [],
            "url_options": {"method": "GET"},
        }],
        "options": {
            "cellHeight": "sm",
            "showHeader": True,
            "sortBy": [{"desc": False, "displayName": "items"}],
        },
        "fieldConfig": {
            "defaults": {
                "custom": {
                    "align": "auto",
                    "cellOptions": {"type": "auto"},
                    "footer": {"reducers": []},
                    "inspect": False,
                },
                "mappings": [{
                    "type": "value",
                    "options": {
                        "0 - Normal":   {"color": "green", "index": 1, "text": "✅ Normal"},
                        "1 - Critical": {"color": "red",   "index": 0, "text": "1 - Critical"},
                    },
                }],
                "thresholds": {
                    "mode": "absolute",
                    "steps": [
                        {"value": 0,  "color": "green"},
                        {"value": 80, "color": "red"},
                    ],
                },
            },
            "overrides": [
                {
                    "matcher": {"id": "byName", "options": "Severity"},
                    "properties": [
                        {"id": "custom.cellOptions",
                         "value": {"type": "color-background", "applyToRow": False}},
                    ],
                },
                {
                    "matcher": {"id": "byName", "options": "Description"},
                    "properties": [
                        {"id": "custom.width", "value": 474},
                    ],
                },
            ],
        },
    })

    return {
        "uid": "retail-login-slo",
        "title": "Executive SLO Dashboard",
        "timezone": "browser",
        "refresh": "5s",
        "schemaVersion": 39,
        "time": {"from": "now-6h", "to": "now"},
        "timepicker": {},
        "fiscalYearStartMonth": 0,
        "tags": [],
        "links": [],
        "liveNow": False,
        "preload": False,
        "variables": [],
        "panels": panels,
    }

def build_paloalto_dashboard(settings: Settings) -> dict[str, Any]:
    infinity_uid = settings.grafana_infinity_datasource_uid or "local-json-poc"
    base_url = settings.grafana_json_base_url.rstrip("/")
 
    # Shared columns for all stat panels — matches Grafana Cloud exactly
    stat_columns = [
        {"selector": "metric_value", "text": "metric_value", "type": "number"},
        {"selector": "metric_name",  "text": "metric_name",  "type": "string"},
        {"selector": "run_id",       "text": "run_id",       "type": "string"},
        {"selector": "timestamp",    "text": "timestamp",    "type": "time"},
    ]
 
    def stat_target(metric_name: str) -> dict[str, Any]:
        return {
            "refId": "A",
            "type": "json",
            "source": "url",
            "format": "table",
            "url": f"{base_url}/api/paloalto-evidence?metric_name={metric_name}",
            "parser": "backend",
            "root_selector": "items",
            "columns": stat_columns,
            "filters": [],
            "global_query_id": "",
            "url_options": {"data": "", "method": "GET"},
        }
 
    def stat_panel(pid: int, title: str, desc: str, metric_name: str, unit: str | None, x: int, w: int = 4) -> dict[str, Any]:
        fc: dict[str, Any] = {
            "thresholds": {
                "mode": "absolute",
                "steps": [
                    {"value": 0, "color": "green"},
                    {"value": 1, "color": "red"},
                ],
            },
            "color": {"mode": "thresholds"},
        }
        if unit:
            fc["unit"] = unit
        return {
            "id": pid,
            "type": "stat",
            "title": title,
            "description": desc,
            "links": [],
            "gridPos": {"x": x, "y": 0, "w": w, "h": 5},
            "datasource": {"type": "yesoreyeram-infinity-datasource", "uid": infinity_uid},
            "targets": [stat_target(metric_name)],
            "options": {
                "colorMode": "background",
                "graphMode": "none",
                "justifyMode": "auto",
                "orientation": "auto",
                "percentChangeColorMode": "standard",
                "reduceOptions": {
                    "calcs": ["lastNotNull"],
                    "fields": "",
                    "values": False,
                },
                "showPercentChange": False,
                "textMode": "auto",
                "wideLayout": True,
            },
            "fieldConfig": {"defaults": fc, "overrides": []},
        }
 
    # Evidence table overrides — exactly matching Grafana Cloud saved version
    # Note: metric_name has TWO overrides (color-background + width), split across two entries
    # metric_value also has TWO overrides (width + color-background), matching Grafana Cloud order
    evidence_overrides: list[dict[str, Any]] = [
        {
            "matcher": {"id": "byName", "scope": "series", "options": "metric_name"},
            "properties": [
                {"id": "custom.cellOptions", "value": {"type": "color-background"}},
                {"id": "custom.width", "value": 197},
            ],
        },
        {
            "matcher": {"id": "byName", "options": "event_line"},
            "properties": [
                {"id": "custom.width", "value": 485},
            ],
        },
        {
            "matcher": {"id": "byName", "options": "app_id"},
            "properties": [
                {"id": "custom.width", "value": 70},
            ],
        },
        {
            "matcher": {"id": "byName", "options": "metric_value"},
            "properties": [
                {"id": "custom.width", "value": 115},
            ],
        },
        {
            "matcher": {"id": "byName", "scope": "series", "options": "metric_value"},
            "properties": [
                {"id": "custom.cellOptions", "value": {"type": "color-background"}},
            ],
        },
    ]
 
    return {
        "uid": "retail-login-paloalto",
        "title": "Palo Alto SecOps Evidence",
        "timezone": "browser",
        "refresh": "5s",
        "schemaVersion": 39,
        "time": {"from": "now-6h", "to": "now"},
        "timepicker": {},
        "fiscalYearStartMonth": 0,
        "tags": [],
        "links": [],
        "liveNow": False,
        "preload": False,
        "variables": [],
        "panels": [
 
            # ── Row 1: Four stat panels (no evidence score) ──────────────────
            stat_panel(13, "Palo Alto Policy Deny Rate",   "Palo Alto Event Feed", "paloalto_policy_deny_rate",   "percent", x=0,  w=6),
            stat_panel(12, "Palo Alto Session Drop Count", "Palo Alto Event Feed", "paloalto_session_drop_count", None,      x=6,  w=6),
            stat_panel(11, "Palo Alto TCP Reset Count",    "Palo Alto Event Feed", "paloalto_tcp_reset_count",    None,      x=12, w=6),
            stat_panel(10, "Palo Alto Threat Log Count",   "Palo Alto Event Feed", "paloalto_threat_log_count",   None,      x=18, w=6),
 
            # ── Row 2: Full evidence detail table ────────────────────────────
            {
                "id": 14,
                "type": "table",
                "title": "Palo Alto Event Evidence",
                "description": "Palo Alto event evidence from the local JSON datasource path.",
                "links": [],
                "gridPos": {"x": 0, "y": 5, "w": 24, "h": 7},
                "datasource": {"type": "yesoreyeram-infinity-datasource", "uid": infinity_uid},
                "targets": [{
                    "refId": "A",
                    "type": "json",
                    "source": "url",
                    "format": "table",
                    "url": f"{base_url}/api/paloalto-evidence",
                    "parser": "backend",
                    "root_selector": "items",
                    "columns": [
                        {"selector": "timestamp",    "text": "timestamp",    "type": "time"},
                        {"selector": "event_line",   "text": "event_line",   "type": "string"},
                        {"selector": "metric_name",  "text": "metric_name",  "type": "string"},
                        {"selector": "metric_value", "text": "metric_value", "type": "number"},
                        {"selector": "device_name",  "text": "device_name",  "type": "string"},
                        {"selector": "zone",         "text": "zone",         "type": "string"},
                        {"selector": "rule",         "text": "rule",         "type": "string"},
                        {"selector": "app_id",       "text": "app_id",       "type": "string"},
                        {"selector": "destination",  "text": "destination",  "type": "string"},
                        {"selector": "run_id",       "text": "run_id",       "type": "string"},
                    ],
                    "url_options": {"method": "GET"},
                }],
                "options": {
                    "cellHeight": "sm",
                    "showHeader": True,
                    "sortBy": [{"desc": False, "displayName": "metric_value"}],
                },
"fieldConfig": {
                    "defaults": {
                        "custom": {
                            "align": "auto",
                            "cellOptions": {"type": "auto"},
                            "footer": {"reducers": []},
                            "inspect": False,
                        },
                        "thresholds": {
                            "mode": "absolute",
                            "steps": [
                                {"value": 0, "color": "blue"},   # ← changed from green
                                {"value": 0, "color": "green"},  # ← added
                                {"value": 1, "color": "red"},
                            ],
                        },
                    },
                    "overrides": evidence_overrides,
                },
            },
        ],
    }

def build_dashboard_payload(settings: Settings) -> list[dict[str, Any]]:
    slo = build_slo_dashboard(settings)
    pa_dashboard = build_paloalto_dashboard(settings)
    return [slo, pa_dashboard]
    
def build_alert_rule_payload(settings: Any, infinity_uid: str) -> dict[str, Any]:
    return {
        "uid": "slo-breach-rule",
        "title": "Correlated SLO Breach Rule",
        "condition": "C",
        "data": [
            {
                "refId": "A",
                "datasourceUid": infinity_uid,
                "relativeTimeRange": {"from": 600, "to": 0},
                "model": {
                    "refId": "A",
                    "type": "json",
                    "source": "url",
                    "format": "table",
                    "url": f"{settings.grafana_json_base_url.rstrip('/')}/api/slo-state",
                    "parser": "backend",
                    "root_selector": "items",
                    # FIX: Only pull current_value — prevents duplicate label sets
                    # by not importing state/run_id/updated_at as label dimensions
                    "columns": [
                        {"selector": "current_value", "text": "current_value", "type": "number"},
                        {"selector": "mapped_slo", "text": "mapped_slo", "type": "string"},
                        {"selector": "service", "text": "service", "type": "string"},
                        {"selector": "journey", "text": "journey", "type": "string"},
                    ],
                    "url_options": {"method": "GET"}
                }
            },
            {
                "refId": "B",
                "datasourceUid": "-100",
                "relativeTimeRange": {"from": 600, "to": 0},
                "model": {
                    "refId": "B",
                    "type": "reduce",
                    "reducer": "last",
                    "expression": "A"
                }
            },
            {
                "refId": "C",
                "datasourceUid": "-100",
                "relativeTimeRange": {"from": 600, "to": 0},
                "model": {
                    "refId": "C",
                    "type": "math",
                    "expression": "$B < 95"
                }
            }
        ],
        "folderUID": settings.grafana_folder_uid or "correlator-poc",
        "ruleGroup": "slo-breach",
        "noDataState": "NoData",
        "execErrState": "Error",
        "for": "0s",
        "annotations": {"summary": "AI Correlator detected SLO Breach."},
        "labels": {
            "severity": "critical",
            "poc_target": "servicenow_relay",
            "run_id": "dynamic-run"
        }
    }

def build_contact_point_payload(settings) -> dict:
    import base64

    body_template = (
        '{{- $alert := index .Alerts 0 -}}\n'
        '{\n'
        '  "records": [\n'
        '    {\n'
        '      "source": "Grafana",\n'
        '      "node": "{{ if $alert.Labels.service }}{{ $alert.Labels.service }}{{ else }}MIP i-Akaun Login{{ end }}",\n'
        '      "type": "SLO Breach",\n'
        '      "resource": "{{ if $alert.Labels.mapped_slo }}{{ $alert.Labels.mapped_slo }}{{ else }}i-Akaun Success Rate SLO{{ end }}",\n'
        '      "severity": "1",\n'
        '      "message_key": "{{ if $alert.Labels.active_incident_id }}{{ $alert.Labels.active_incident_id }}{{ else }}{{ $alert.Fingerprint }}{{ end }}",\n'
        '      "description": "[SLO Breach] {{ if $alert.Labels.journey }}{{ $alert.Labels.journey }}{{ else }}i-Akaun Login{{ end }} SLO dropped below 95% (Target: >95%).",\n'
        '      "additional_info": "{ \\"run_id\\": \\"{{ $alert.Labels.run_id }}\\" }"\n'
        '    }\n'
        '  ]\n'
        '}'
    )

    return {
        "uid": "servicenow-webhook",
        "name": "ServiceNow EM",
        "type": "webhook",
        "settings": {
            "url": "https://dev272574.service-now.com/api/global/em/jsonv2",
            "httpMethod": "POST",
            "username": "dtdata",
            "httpBody": body_template,      # ← old field, some Grafana versions
        },
        "secureSettings": {
            "password": "<yY27@mAbY8Y+",
        },
        "disableResolveMessage": False,
    }

def build_policy_payload(settings: Any, existing_policy: dict[str, Any]) -> dict[str, Any]:
    if not existing_policy:
        existing_policy = {"receiver": "grafana-default-email", "routes": []}
    routes = existing_policy.get("routes", [])
    
    # Clean up any old misnamed routes
    routes = [r for r in routes if r.get("receiver") not in (
        "correlator-servicenow-relay", "ServiceNow EM"
    )]
    
    routes.append({
        "receiver": "ServiceNow EM",  # ← exact contact point name
        "object_matchers": [["poc_target", "=", "servicenow_relay"]],
        "continue": False
    })
    
    existing_policy["routes"] = routes
    return existing_policy

def _infinity_target(ref_id: str, settings: Any, endpoint: str, filter_columns: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    url = f"{settings.grafana_json_base_url.rstrip('/')}{endpoint}"
    target = {
        "refId": ref_id,
        "type": "json",
        "source": "url",
        "format": "table",
        "url": url,
        "parser": "backend",
        "root_selector": "items",
        "url_options": {"method": "GET"}
    }
    if filter_columns:
        target["columns"] = filter_columns
    return target

def _stat_panel(
    panel_id: int,
    title: str,
    target: dict[str, Any],
    unit: str,
    color_mode: str,
    datasource_uid: str,
    datasource_type: str,
    grid_pos: dict[str, int],
    no_value: str = "0"
) -> dict[str, Any]:
    return {
        "id": panel_id,
        "title": title,
        "type": "stat",
        "datasource": {"type": datasource_type, "uid": datasource_uid},
        "targets": [target],
        "gridPos": grid_pos,
        "fieldConfig": {
            "defaults": {
                "unit": unit,
                "color": {"mode": color_mode},
                "noValue": no_value,
                "thresholds": {"mode": "absolute", "steps": [{"color": "green", "value": None}, {"color": "red", "value": 80}]}
            },
            "overrides": []
        },
        "options": {
            "colorMode": color_mode,
            "graphMode": "none",
            "justifyMode": "auto"
        }
    }

def _table_panel(
    panel_id: int,
    title: str,
    datasource_uid: str,
    datasource_type: str,
    target: dict[str, Any],
    grid_pos: dict[str, int]
) -> dict[str, Any]:
    return {
        "id": panel_id,
        "title": title,
        "type": "table",
        "datasource": {"type": datasource_type, "uid": datasource_uid},
        "targets": [target],
        "gridPos": grid_pos,
        "options": {
            "showHeader": True,
            "cellHeight": "sm"
        },
        "fieldConfig": {
            "defaults": {
                "custom": {"align": "auto"}
            },
            "overrides": []
        }
    }
