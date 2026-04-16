# Architecture

## Summary

This POC runs one local FastAPI app and provisions dashboards plus alerting into an existing Grafana instance. Grafana is not the correlator. Correlation happens inside the local app.

The default design uses exactly two Grafana data inputs:

1. Dynatrace datasource
   Used only for Dynatrace response-time and failure-rate evidence.

2. Infinity datasource over local JSON endpoints
   Used for Palo Alto event evidence, correlated incident state, Login SLO state, and run status.

Prometheus is not part of the default flow.

## Exact Data Flow

1. App startup
   - SQLite schema is created
   - canonical SLO row is initialized for `MIP I-Akaun / User Login / Login Success Rate`
   - initial SLO state is `100`

2. Demo or live run reset
   - `POST /api/scenario/reset`
   - archives any active correlated incidents
   - marks older runs inactive
   - sets Login SLO back to `100`
   - records a reset transition in `slo_history`
   - creates a new `run_id`, `run_started_at`, and `scenario_id`

3. Trigger
   - `POST /api/scenario/trigger`
   - Dynatrace adapter emits:
     - response time degradation
     - failure rate increase
   - Palo Alto evidence service emits:
     - `paloalto_policy_deny_rate`
     - `paloalto_session_drop_count`
     - `paloalto_tcp_reset_count`
     - `paloalto_threat_log_count`
     - `paloalto_login_path_evidence_score`
     - `paloalto_incident_active`

4. Normalization and correlation
   - the app stores normalized signal rows with `run_id`
   - the correlation engine evaluates service match, journey match, mapped SLO match, source diversity, time window, symptom-family coverage, and text overlap
   - it creates one `correlated_slo_breach` incident when all required signals exist for the current run

5. SLO state update
   - when the correlated incident becomes active, the app updates the Login SLO from `100` to `80`
   - the app records the transition in `slo_history`

6. Grafana visualization
   - Dynatrace datasource panels show Dynatrace evidence
   - Infinity datasource panels read:
     - `/api/paloalto-evidence`
     - `/api/correlated-incidents`
     - `/api/slo-state`
     - `/api/run-status`

7. Grafana alerting
   - Grafana-managed alert rule evaluates the local correlated state only
   - the rule fires when correlated incident state is active and current SLO is `<= 80`
   - Grafana webhook sends the consolidated alert to `/api/relay/grafana`

8. ServiceNow delivery
   - local relay validates required fields
   - if `correlation_key`, `run_id`, `incident_type`, or `mapped_slo` are missing, it rejects the payload with `400`
   - otherwise it transforms the alert into the target ServiceNow incident payload
   - if live ServiceNow credentials are missing, it sends to the built-in preview receiver instead

## Where Correlation Happens

Correlation happens inside the local Python app in `app/services/correlation.py`.

Grafana does not perform correlation. Grafana only:

- visualizes evidence and state
- evaluates the final correlated breach condition
- sends the downstream alert

## Where SLO State Is Stored

SLO state is stored in SQLite tables:

- `slo_state`
- `slo_history`

Important behavior:

- startup initializes the SLO to `100`
- reset restores the SLO to `100`
- correlation updates it to `80`
- history records every transition so Grafana can show both the initial and breached state

## How Palo Alto Evidence Is Generated

The Palo Alto evidence generator creates deterministic evidence rows for the current run. Each row includes:

- `run_id`
- `service`
- `journey`
- metric name
- metric value
- timestamp
- Palo Alto device metadata

Grafana reads these rows through the Infinity datasource and displays them under the `Palo Alto Event Feed` section.

Internal note:

- Palo Alto evidence is simulated for this POC.

## How Grafana Reads The Data

Dynatrace datasource:

- response-time degradation evidence
- failure-rate increase evidence
- recent Dynatrace event feed

Infinity datasource:

- current SLO stat from `/api/slo-state`
- SLO transition history from `/api/slo-state`
- correlated incident state from `/api/correlated-incidents`
- grouped evidence summary from `/api/correlated-incidents`
- Palo Alto metrics from `/api/paloalto-evidence`
- alert-friendly current run row from `/api/run-status`

## How Grafana Sends Downstream To ServiceNow

Grafana contact point:

- webhook
- target URL: `/api/relay/grafana`

Relay behavior:

- extracts labels and annotations from Grafana webhook payload
- requires `correlation_key`, `run_id`, `incident_type`, and `mapped_slo`
- looks up the exact incident by `run_id + correlation_key`
- never falls back to “latest incident”
- transforms the payload into the ServiceNow incident shape
- posts to real ServiceNow or the local preview receiver
