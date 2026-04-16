from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: str = Field(default="local", alias="APP_ENV")
    demo_mode: bool = Field(default=True, alias="DEMO_MODE")
    live_vendor_mode: bool = Field(default=False, alias="LIVE_VENDOR_MODE")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    poc_scenario_id: str = Field(default="login_slo_dynatrace_paloalto", alias="POC_SCENARIO_ID")
    local_grafana_mode: bool = Field(default=False, alias="LOCAL_GRAFANA_MODE")
    app_host: str = Field(default="127.0.0.1", alias="APP_HOST")
    app_port: int = Field(default=8010, alias="APP_PORT")
    app_db_path: str = Field(default="data/correlator.db", alias="APP_DB_PATH")
    app_request_timeout_seconds: int = Field(default=20, alias="APP_REQUEST_TIMEOUT_SECONDS")
    max_retry_attempts: int = Field(default=3, alias="MAX_RETRY_ATTEMPTS")
    retry_backoff_seconds: float = Field(default=1.5, alias="RETRY_BACKOFF_SECONDS")

    service_name: str = Field(default="MIP I-Akaun", alias="SERVICE_NAME")
    journey_name: str = Field(default="User Login", alias="JOURNEY_NAME")
    mapped_slo_name: str = Field(default="Login Success Rate", alias="MAPPED_SLO_NAME")
    initial_slo_value: int = Field(default=100, alias="INITIAL_SLO_VALUE")
    breached_slo_value: int = Field(default=80, alias="BREACHED_SLO_VALUE")
    correlation_time_window_seconds: int = Field(default=300, alias="CORRELATION_TIME_WINDOW_SECONDS")
    correlation_min_confidence: float = Field(default=0.9, alias="CORRELATION_MIN_CONFIDENCE")

    dynatrace_base_url: str = Field(default="", alias="DYNATRACE_BASE_URL")
    dynatrace_api_token: str = Field(default="", alias="DYNATRACE_API_TOKEN")
    dynatrace_platform_token: str = Field(default="", alias="DYNATRACE_PLATFORM_TOKEN")
    dynatrace_trigger_mode: str = Field(default="events_api", alias="DYNATRACE_TRIGGER_MODE")
    dynatrace_target_entity_selector: str = Field(default="", alias="DYNATRACE_TARGET_ENTITY_SELECTOR")
    dynatrace_login_service_entity: str = Field(default="", alias="DYNATRACE_LOGIN_SERVICE_ENTITY")
    dynatrace_login_api_entity: str = Field(default="", alias="DYNATRACE_LOGIN_API_ENTITY")
    dynatrace_validate_problems: bool = Field(default=True, alias="DYNATRACE_VALIDATE_PROBLEMS")
    dynatrace_verify_tls: bool = Field(default=True, alias="DYNATRACE_VERIFY_TLS")
    dynatrace_response_time_title: str = Field(
        default="Response time degradation: EPF i-Akaun",
        alias="DYNATRACE_RESPONSE_TIME_TITLE",
    )
    dynatrace_failure_rate_title: str = Field(
        default="Failure rate increase: EPF i-Akaun",
        alias="DYNATRACE_FAILURE_RATE_TITLE",
    )

    grafana_base_url: str = Field(default="", alias="GRAFANA_BASE_URL")
    grafana_service_account_token: str = Field(default="", alias="GRAFANA_SERVICE_ACCOUNT_TOKEN")
    grafana_admin_user: str = Field(default="", alias="GRAFANA_ADMIN_USER")
    grafana_admin_password: str = Field(default="", alias="GRAFANA_ADMIN_PASSWORD")
    grafana_folder_uid: str = Field(default="retail-login-corr", alias="GRAFANA_FOLDER_UID")
    grafana_datasource_mode: str = Field(default="dynatrace_plus_infinity", alias="GRAFANA_DATASOURCE_MODE")
    grafana_dynatrace_datasource_uid: str = Field(default="", alias="GRAFANA_DYNATRACE_DATASOURCE_UID")
    grafana_infinity_datasource_uid: str = Field(default="", alias="GRAFANA_INFINITY_DATASOURCE_UID")
    grafana_json_base_url: str = Field(default="http://127.0.0.1:8010", alias="GRAFANA_JSON_BASE_URL")
    grafana_provision_datasources: bool = Field(default=True, alias="GRAFANA_PROVISION_DATASOURCES")
    grafana_dashboard_uid: str = Field(default="retail-login-poc", alias="GRAFANA_DASHBOARD_UID")
    grafana_alert_rule_uid: str = Field(default="retail-login-breach", alias="GRAFANA_ALERT_RULE_UID")
    grafana_contact_point_uid: str = Field(default="servicenow-relay", alias="GRAFANA_CONTACT_POINT_UID")
    grafana_notification_policy_receiver: str = Field(default="correlator-servicenow-relay", alias="GRAFANA_NOTIFICATION_POLICY_RECEIVER")

    servicenow_base_url: str = Field(default="", alias="SERVICENOW_BASE_URL")
    servicenow_username: str = Field(default="", alias="SERVICENOW_USERNAME")
    servicenow_password: str = Field(default="", alias="SERVICENOW_PASSWORD")
    servicenow_table: str = Field(default="incident", alias="SERVICENOW_TABLE")
    servicenow_assignment_group: str = Field(default="", alias="SERVICENOW_ASSIGNMENT_GROUP")
    servicenow_cmdb_ci: str = Field(default="", alias="SERVICENOW_CMDB_CI")
    servicenow_use_direct_incident: bool = Field(default=True, alias="SERVICENOW_USE_DIRECT_INCIDENT")

    paloalto_device_name: str = Field(default="PA_FW_EDGE_01", alias="PALOALTO_DEVICE_NAME")
    paloalto_zone: str = Field(default="zone_untrust_to_app", alias="PALOALTO_ZONE")
    paloalto_rule: str = Field(default="rule_login_allow", alias="PALOALTO_RULE")
    paloalto_app_id: str = Field(default="ssl", alias="PALOALTO_APP_ID")
    paloalto_destination: str = Field(default="app-gateway-login", alias="PALOALTO_DESTINATION")
    paloalto_evidence_title: str = Field(default="", alias="PALOALTO_EVIDENCE_TITLE")
    paloalto_metrics_mode: str = Field(default="json", alias="PALOALTO_METRICS_MODE")
    paloalto_baseline_deny_rate: int = Field(default=0, alias="PALOALTO_BASELINE_DENY_RATE")
    paloalto_triggered_deny_rate: int = Field(default=18, alias="PALOALTO_TRIGGERED_DENY_RATE")
    paloalto_triggered_drop_count: int = Field(default=47, alias="PALOALTO_TRIGGERED_DROP_COUNT")
    paloalto_triggered_reset_count: int = Field(default=22, alias="PALOALTO_TRIGGERED_RESET_COUNT")
    paloalto_triggered_threat_log_count: int = Field(default=13, alias="PALOALTO_TRIGGERED_THREAT_LOG_COUNT")
    paloalto_triggered_login_path_evidence_score: float = Field(default=88, alias="PALOALTO_TRIGGERED_LOGIN_PATH_EVIDENCE_SCORE")

    @computed_field
    @property
    def app_base_url(self) -> str:
        return f"http://{self.app_host}:{self.app_port}"

    @computed_field
    @property
    def sqlite_path(self) -> str:
        return str(Path(self.app_db_path).resolve())

    @computed_field
    @property
    def dynatrace_api_type(self) -> Literal["saas", "managed", "url"]:
        parsed = urlparse(self.dynatrace_base_url)
        netloc = parsed.netloc or parsed.path
        if ".live.dynatrace.com" in netloc:
            return "saas"
        if "/e/" in self.dynatrace_base_url:
            return "managed"
        return "url"

    @computed_field
    @property
    def dynatrace_environment_id(self) -> str:
        if not self.dynatrace_base_url:
            return ""
        parsed = urlparse(self.dynatrace_base_url)
        netloc = parsed.netloc or parsed.path
        if ".live.dynatrace.com" in netloc:
            return netloc.split(".")[0]
        if "/e/" in self.dynatrace_base_url:
            return self.dynatrace_base_url.rstrip("/").split("/e/")[-1]
        return self.dynatrace_base_url

    @computed_field
    @property
    def dynatrace_managed_domain(self) -> str:
        if self.dynatrace_api_type != "managed" or not self.dynatrace_base_url:
            return ""
        parsed = urlparse(self.dynatrace_base_url)
        return parsed.netloc

    @computed_field
    @property
    def relay_target_url(self) -> str:
        return f"{self.grafana_json_base_url.rstrip('/')}/api/relay/grafana"

    @computed_field
    @property
    def local_servicenow_target_url(self) -> str:
        return f"{self.grafana_json_base_url.rstrip('/')}/api/servicenow-preview/incident"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
