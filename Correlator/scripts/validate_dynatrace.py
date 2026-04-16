from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.adapters.dynatrace import DynatraceAdapter
from app.core.config import get_settings
from app.models.schemas import RunContext
from app.services.state_store import StateStore
from app.core.database import Database


def main() -> int:
    settings = get_settings()
    if not (settings.dynatrace_base_url and settings.dynatrace_api_token):
        print("Dynatrace validation skipped because live Dynatrace config is missing.")
        return 0

    store = StateStore(Database(settings.sqlite_path))
    active_run = store.get_active_run()
    if not active_run:
        active_run = RunContext(
            run_id="manual-check",
            scenario_id=settings.poc_scenario_id,
            run_started_at=store.get_slo_state(settings.service_name, settings.journey_name, settings.mapped_slo_name).updated_at,
            mode="manual",
            status="ready",
        )
    adapter = DynatraceAdapter(settings)
    result = adapter.fetch_recent_events_or_problems(active_run)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
