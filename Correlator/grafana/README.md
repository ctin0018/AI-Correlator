# Grafana Assets

This folder contains inspectable Grafana provisioning artifacts for the existing-Grafana-only flow.

- `dashboard_preview.json`
  Preview payload for `POST /api/dashboards/db`

- `alert_rule_preview.json`
  Preview payload for `POST /api/v1/provisioning/alert-rules`

The source of truth is still the Python builder in `app/services/grafana_assets.py`, which fills datasource UIDs and URLs from environment variables.
