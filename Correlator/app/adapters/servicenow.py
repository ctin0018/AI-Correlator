from __future__ import annotations

import logging
import time
from typing import Any

import requests

from app.core.config import Settings

LOGGER = logging.getLogger(__name__)


class ServiceNowAdapter:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def create_incident(self, payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        if self._use_local_preview_target():
            response = requests.post(
                self.settings.local_servicenow_target_url,
                json=payload,
                timeout=self.settings.app_request_timeout_seconds,
            )
            response.raise_for_status()
            return self.settings.local_servicenow_target_url, response.json()

        url = f"{self.settings.servicenow_base_url.rstrip('/')}/api/global/em/jsonv2"
        last_error: Exception | None = None
        for attempt in range(1, self.settings.max_retry_attempts + 1):
            try:
                response = requests.post(
                    url,
                    json=payload,
                    auth=(self.settings.servicenow_username, self.settings.servicenow_password),
                    timeout=self.settings.app_request_timeout_seconds,
                )
                response.raise_for_status()
                return url, response.json()
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                LOGGER.warning("ServiceNow request attempt %s failed: %s", attempt, exc)
                if attempt == self.settings.max_retry_attempts:
                    break
                time.sleep(self.settings.retry_backoff_seconds * attempt)
        raise RuntimeError("ServiceNow incident creation failed") from last_error

    def _use_local_preview_target(self) -> bool:
        return not (
            self.settings.live_vendor_mode
            and self.settings.servicenow_base_url
            and self.settings.servicenow_username
            and self.settings.servicenow_password
        )
