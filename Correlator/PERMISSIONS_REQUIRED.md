# Permissions Required

This file lists the minimum live-mode permissions and the most common failure modes.

## Dynatrace

Base URL:

- `DYNATRACE_BASE_URL`

Auth method:

- `Authorization: Api-Token <token>`

Mandatory scopes:

- `events.ingest`
- `events.read`

Optional scopes:

- `problems.read`
- platform token scopes only if you later use Grail queries

Used for:

- `POST /api/v2/events/ingest`
- `GET /api/v2/events`
- optional `GET /api/v2/problems`

How to test:

- Run `python scripts/validate_dynatrace.py`
- Or trigger a live run with `python scripts/demo_trigger.py`

Likely errors:

- `401` or `403`: token missing or missing scopes
- `400`: invalid `entitySelector` or payload
- empty validation results: event ingested but your tenant query path, selector, or time window did not return it

## Grafana

Base URL:

- `GRAFANA_BASE_URL`

Auth method:

- service account token in `Authorization: Bearer <token>`
- or basic auth with admin credentials

Mandatory capabilities:

- read/write datasources
- read/write folders
- read/write dashboards
- read/write Grafana-managed alert rules
- read/write contact points and notification policies

Plugin prerequisites:

- `grafana-dynatrace-datasource`
- `yesoreyeram-infinity-datasource`

How to test:

- Run `python scripts/provision_grafana.py`
- Run `python scripts/validate_grafana.py`

Likely errors:

- `401` or `403`: token lacks admin or provisioning rights
- `404` on plugin settings: required plugin is not installed
- datasource creation succeeds but dashboard panels fail: datasource plugin exists but is misconfigured

## ServiceNow

Base URL:

- `SERVICENOW_BASE_URL`

Auth method:

- basic auth with `SERVICENOW_USERNAME` and `SERVICENOW_PASSWORD`

Mandatory capabilities:

- create records on `/api/now/table/incident`
- access to fields used by the payload, including `cmdb_ci`

Optional but common tenant-specific requirements:

- assignment group write access
- custom `u_*` field write access

How to test:

- Leave credentials blank and use the local preview receiver in demo mode
- For live mode, send a valid webhook payload through `/api/relay/grafana`

Likely errors:

- `401` or `403`: invalid credentials or table ACL restrictions
- `400`: custom field names or required fields differ in your instance
- `404`: wrong table path or instance URL

## Mandatory Vs Optional Summary

Mandatory for live mode:

- Dynatrace token with `events.ingest` and `events.read`
- Existing Grafana instance with provisioning rights
- Existing Grafana instance able to reach `GRAFANA_JSON_BASE_URL`

Optional:

- Dynatrace `problems.read`
- ServiceNow live delivery credentials
- pre-created datasource UIDs
