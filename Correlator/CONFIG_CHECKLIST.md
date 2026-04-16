# Live Mode Config Checklist

Fill these values before `LIVE_VENDOR_MODE=true` works end to end.

## Mandatory For Existing Grafana

- `GRAFANA_BASE_URL`
- `GRAFANA_SERVICE_ACCOUNT_TOKEN` or `GRAFANA_ADMIN_USER` and `GRAFANA_ADMIN_PASSWORD`
- `GRAFANA_JSON_BASE_URL`

Notes:

- Grafana is not started locally by this repo.
- Grafana must already exist and be reachable.
- Grafana must be able to reach `GRAFANA_JSON_BASE_URL`.
- Default design uses two data inputs only: Dynatrace datasource plus Infinity datasource.

## Mandatory For Dynatrace Live Triggering

- `DYNATRACE_BASE_URL`
- `DYNATRACE_API_TOKEN`
- one of:
  - `DYNATRACE_TARGET_ENTITY_SELECTOR`
  - `DYNATRACE_LOGIN_SERVICE_ENTITY`
  - `DYNATRACE_LOGIN_API_ENTITY`

Notes:

- Primary live trigger path is Dynatrace Events API v2.
- Validation is based on current-run correlation IDs, run metadata, and timestamp floor.

## Optional But Helpful For Grafana Provisioning

- `GRAFANA_DYNATRACE_DATASOURCE_UID`
- `GRAFANA_INFINITY_DATASOURCE_UID`
- `GRAFANA_FOLDER_UID`

If you leave datasource UIDs blank and `GRAFANA_PROVISION_DATASOURCES=true`, the provisioning script tries to create the datasources for you.

## Mandatory For Real ServiceNow Delivery

- `SERVICENOW_BASE_URL`
- `SERVICENOW_USERNAME`
- `SERVICENOW_PASSWORD`
- `SERVICENOW_CMDB_CI`

Recommended:

- `SERVICENOW_ASSIGNMENT_GROUP`

If these are blank, the local relay sends to the built-in preview receiver instead.

## Plugin Prerequisites In Existing Grafana

- `grafana-dynatrace-datasource`
- `yesoreyeram-infinity-datasource`

## SLO Reset Expectations

Before every new demo run:

- `/api/scenario/reset` must set the Login SLO back to `100`
- active correlated incidents must be cleared
- the next run must start cleanly

## Quick Verification Order

1. Run `python scripts/check_config.py`
2. Start or ensure the local app is running
3. Run `python scripts/provision_grafana.py`
4. Run `python scripts/demo_trigger.py`
5. Run `python scripts/validate_demo.py`
