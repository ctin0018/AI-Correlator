import sys
from pathlib import Path

ROOT = Path("C:/Users/TingLikMing/Downloads/Correlator/Correlator")
grafana_assets_path = ROOT / "app/services/grafana_assets.py"

patch = """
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
"""

with open(grafana_assets_path, "a", encoding="utf-8") as f:
    f.write(patch)

print("Helpers appended")
