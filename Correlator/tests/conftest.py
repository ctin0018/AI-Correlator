from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import build_app


@pytest.fixture()
def settings(tmp_path: Path) -> Settings:
    return Settings(
        APP_ENV="test",
        DEMO_MODE=True,
        LIVE_VENDOR_MODE=False,
        LOG_LEVEL="INFO",
        APP_HOST="127.0.0.1",
        APP_PORT=8011,
        APP_DB_PATH=str(tmp_path / "correlator.db"),
        GRAFANA_JSON_BASE_URL="http://127.0.0.1:8011",
        GRAFANA_BASE_URL="https://grafana.example.test",
        GRAFANA_SERVICE_ACCOUNT_TOKEN="token",
        GRAFANA_DYNATRACE_DATASOURCE_UID="dynatrace-poc",
        GRAFANA_INFINITY_DATASOURCE_UID="local-json-poc",
    )


@pytest.fixture()
def client(settings: Settings) -> TestClient:
    app = build_app(settings)
    with TestClient(app) as test_client:
        yield test_client
