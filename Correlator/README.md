# Local Correlator POC

This repo builds a runnable laptop-only POC for one deterministic scenario:

- Dynatrace response time degradation event
- Dynatrace failure rate increase event
- Palo Alto event evidence
- AI-assisted correlation into one breach event
- Login SLO transition from `100` to `80`
- Grafana-managed alert from the correlated breach only
- ServiceNow delivery through Grafana webhook -> local relay

## What This Project Runs

The repo runs one local Python app only. It does not start Docker, Grafana, or Prometheus.

- Local app: FastAPI + SQLite
- Existing Grafana instance: provisioned through API only
- Dynatrace: live API in `LIVE_VENDOR_MODE=true`, simulated in `DEMO_MODE=true`
- Palo Alto evidence: provided by the local POC evidence generator
- ServiceNow: real API when credentials exist, otherwise the local preview receiver

## Grafana Data Inputs

The default implementation uses exactly two Grafana data inputs:

1. Dynatrace datasource
   Used only for Dynatrace evidence panels.

2. Infinity datasource over local JSON endpoints
   Used for:
   - `/api/paloalto-evidence`
   - `/api/correlated-incidents`
   - `/api/slo-state`
   - `/api/run-status`

Prometheus is not required, not installed, and not started by this repo.

## Login SLO Lifecycle

The Login SLO is data-driven and stored in SQLite.

- App startup initializes `Login Success Rate = 100`
- Every demo run begins with `/api/scenario/reset`
- Reset clears active correlated incident state and sets the SLO back to `100`
- `/api/scenario/trigger` emits the Dynatrace and Palo Alto signals
- Correlation activates one correlated breach event
- The app updates the SLO from `100` to `80`
- Grafana reads both the current SLO and the transition history from `/api/slo-state`

## Local Setup

1. Create a venv and install requirements.

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and fill in the values you have today.

3. Run the config checker.

```powershell
.venv\Scripts\python scripts/check_config.py
```

The checker prints missing values, required permissions, and Grafana plugin warnings. Demo mode still works when live credentials are incomplete.

## One-Click Demo Run

`run_demo.ps1` is the easiest entry point. It creates the venv if needed, installs requirements, runs the config checker, starts the local app if it is not already running, optionally provisions Grafana if credentials are present, resets the scenario, triggers the incident, and prints the `run_id`.

```powershell
.\run_demo.ps1
```

You can also run the one-click Python runner directly:

```powershell
.venv\Scripts\python scripts/demo_trigger.py
```

## Demo Mode

Use demo mode when you want the full local pipeline without real vendor credentials.

```env
DEMO_MODE=true
LIVE_VENDOR_MODE=false
```

What still works in demo mode:

- Reset lifecycle
- Dynatrace signal simulation with the same normalized schema
- Palo Alto evidence generation
- Correlation engine
- SLO `100 -> 80`
- Grafana Infinity datasource path
- Grafana webhook relay
- local ServiceNow preview receiver

What remains live-only:

- Real Dynatrace Events API calls
- Real Dynatrace Grafana datasource queries
- Real ServiceNow incident creation

## Live Mode

Set:

```env
LIVE_VENDOR_MODE=true
DEMO_MODE=false
```

Then fill in:

- `DYNATRACE_BASE_URL`
- `DYNATRACE_API_TOKEN`
- entity selector or entity IDs
- `GRAFANA_BASE_URL`
- `GRAFANA_SERVICE_ACCOUNT_TOKEN`
- `GRAFANA_JSON_BASE_URL`
- `SERVICENOW_*` values if you want real incident creation

Provision Grafana into your existing instance:

```powershell
.venv\Scripts\python scripts/provision_grafana.py
```

## Validation

Run the local validation script:

```powershell
.venv\Scripts\python scripts/validate_demo.py
```

It proves:

- SLO is `100` before trigger
- SLO becomes `80` after correlation
- Palo Alto evidence exists
- One correlated incident exists
- Relay accepts a valid consolidated alert
- Relay rejects a payload missing `run_id`
- Reset returns the SLO to `100` for the next run

Grafana validation:

```powershell
.venv\Scripts\python scripts/validate_grafana.py
```

Dynatrace validation:

```powershell
.venv\Scripts\python scripts/validate_dynatrace.py
```

## Local API Endpoints

- `/health`
- `/api/scenario/reset`
- `/api/scenario/trigger`
- `/api/paloalto-evidence`
- `/api/correlated-incidents`
- `/api/slo-state`
- `/api/run-status`
- `/api/relay/grafana`
- `/api/servicenow-preview/incident`

## Grafana Panels

Dynatrace datasource panels:

- Dynatrace Response Time Degradation Evidence
- Dynatrace Failure Rate Increase Evidence
- Dynatrace Event Feed

Infinity datasource panels:

- Login SLO Current Value
- SLO Transition History
- Correlated Incident Active
- Correlation Confidence Score
- Grouped Source Evidence
- Palo Alto Event Evidence
- Palo Alto Event Feed
- Palo Alto Policy Deny Rate
- Palo Alto Session Drop Count
- Palo Alto TCP Reset Count
- Palo Alto Threat Log Count
- Palo Alto Login Path Evidence Score

## Troubleshooting

- If `check_config.py` warns about `GRAFANA_JSON_BASE_URL`, your Grafana server may not be able to reach your laptop. Use a URL that is reachable from Grafana.
- If Dynatrace panels fail in Grafana, confirm the `grafana-dynatrace-datasource` plugin exists and the datasource token has the scopes listed in [PERMISSIONS_REQUIRED.md](PERMISSIONS_REQUIRED.md).
- If Infinity panels fail, confirm the `yesoreyeram-infinity-datasource` plugin is installed and allowed to call `GRAFANA_JSON_BASE_URL`.
- If the relay returns `400`, inspect the Grafana alert payload. `run_id`, `correlation_key`, `incident_type`, and `mapped_slo` are mandatory.

## Known Limitations

- Demo mode simulates Dynatrace signal creation. Real Dynatrace visualization requires a real Dynatrace datasource and credentials.
- Grafana alert label propagation depends on the Infinity datasource and Grafana alerting behavior. The repo provisions a best-effort alert rule and webhook path, but your Grafana version or plugin version may require minor query tuning.
- This POC uses deterministic scoring and rule-based correlation. It is intentionally named `AI-assisted correlation` or `Correlation Engine (POC)`, not full ML.

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
