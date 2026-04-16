from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.config import get_settings


def wait_for_health(base_url: str, timeout_seconds: int = 30) -> bool:
    started = time.time()
    while time.time() - started < timeout_seconds:
        try:
            response = requests.get(f"{base_url.rstrip('/')}/health", timeout=5)
            if response.status_code == 200:
                return True
        except requests.RequestException:
            pass
        time.sleep(1)
    return False


def ensure_app_running(settings) -> subprocess.Popen[str] | None:
    base_url = settings.app_base_url
    if wait_for_health(base_url, timeout_seconds=2):
        return None
    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        settings.app_host,
        "--port",
        str(settings.app_port),
    ]
    process = subprocess.Popen(
        cmd,
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    if not wait_for_health(base_url, timeout_seconds=30):
        raise RuntimeError("Failed to start local FastAPI app for the demo run.")
    return process


def maybe_provision_grafana(settings) -> None:
    if not settings.grafana_base_url or not (
        settings.grafana_service_account_token or (settings.grafana_admin_user and settings.grafana_admin_password)
    ):
        print("Grafana provisioning skipped because Grafana credentials are not configured.")
        return
    result = subprocess.run(
        [sys.executable, "scripts/provision_grafana.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        print("Grafana provisioning reported an error. Continuing with the local demo flow.")
        print(result.stdout.strip())
        print(result.stderr.strip())
        return
    print("Grafana provisioning completed.")


def main() -> int:
    settings = get_settings()
    process = ensure_app_running(settings)
    if process:
        print(f"Started local app process PID={process.pid}")

    base_url = settings.app_base_url.rstrip("/")
    maybe_provision_grafana(settings)

    reset_response = requests.post(f"{base_url}/api/scenario/reset", timeout=15)
    reset_response.raise_for_status()
    reset_payload = reset_response.json()

    slo_before = requests.get(f"{base_url}/api/slo-state", timeout=15)
    slo_before.raise_for_status()
    before_value = slo_before.json()["items"][0]["current_value"]

    trigger_response = requests.post(f"{base_url}/api/scenario/trigger", timeout=30)
    trigger_response.raise_for_status()
    trigger_payload = trigger_response.json()

    slo_after = requests.get(f"{base_url}/api/slo-state", timeout=15)
    slo_after.raise_for_status()
    after_value = slo_after.json()["items"][0]["current_value"]

    incidents = requests.get(f"{base_url}/api/correlated-incidents", timeout=15)
    incidents.raise_for_status()
    incident_items = incidents.json()["items"]

    summary = {
        "reset_run_id": reset_payload["run"]["run_id"],
        "slo_before_trigger": before_value,
        "trigger_result": trigger_payload,
        "slo_after_trigger": after_value,
        "active_correlated_incidents": len(incident_items),
        "app_base_url": base_url,
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
