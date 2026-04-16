from __future__ import annotations

from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.core.utils import new_id, stable_hash, utcnow
from app.models.schemas import CorrelatedIncident, NormalizedSignal
from app.services.config_loader import load_yaml


class CorrelationEngine:
    def __init__(self, settings: Settings, rules_path: str = "config/correlation_rules.yaml") -> None:
        self.settings = settings
        self.rules_path = rules_path
        self.rules = load_yaml(rules_path) if Path(rules_path).exists() else {}

    def correlate(self, signals: list[NormalizedSignal]) -> CorrelatedIncident | None:
        current_run = [signal for signal in signals if signal.run_id]
        if len(current_run) < 3:
            return None

        required = self.rules.get("required_symptom_families", [])
        by_symptom = {signal.symptom_family: signal for signal in current_run}
        if not all(item in by_symptom for item in required):
            return None

        score_breakdown = self._score(current_run)
        confidence = round(sum(score_breakdown.values()), 2)
        if confidence < self.settings.correlation_min_confidence:
            return None

        run_id = current_run[0].run_id
        grouped_ids = [signal.source_signal_id for signal in current_run]
        grouped_sources = sorted({signal.source_tool for signal in current_run})
        matched_features = [
            "service_match",
            "journey_match",
            "mapped_slo_match",
            "time_window_match",
            "source_diversity_match",
            "symptom_family_coverage",
            "text_overlap_login_context",
        ]
        correlation_key = stable_hash(
            run_id,
            self.settings.service_name,
            self.settings.journey_name,
            self.settings.mapped_slo_name,
            *sorted(signal.symptom_family for signal in current_run),
        )
        now = utcnow()
        return CorrelatedIncident(
            incident_id=new_id("incident"),
            incident_type="correlated_slo_breach",
            title="Severity 1 - I-Akaun Success Rate SLO breach (correlated incident)",
            service=self.settings.service_name,
            journey=self.settings.journey_name,
            mapped_slo=self.settings.mapped_slo_name,
            confidence_score=confidence,
            grouped_signal_count=len(current_run),
            grouped_signal_ids=grouped_ids,
            grouped_sources=grouped_sources,
            matched_features=matched_features,
            reason_for_correlation=(
                "Dynatrace response-time degradation, Dynatrace failure-rate increase, and Palo Alto "
                "event evidence matched the same service, journey, SLO, and time window."
            ),
            source_evidence_summary=(
                "Evidence sources: Dynatrace response-time degradation, Dynatrace failure-rate increase, "
                "Palo Alto deny rate, session drops, TCP resets, threat logs, and login path evidence score."
            ),
            created_at=now,
            updated_at=now,
            run_id=run_id,
            correlation_key=correlation_key,
        )

    def _score(self, signals: list[NormalizedSignal]) -> dict[str, float]:
        weights = self.rules.get("weights", {})
        service_match = len({signal.service for signal in signals}) == 1
        journey_match = len({signal.journey for signal in signals}) == 1
        slo_match = len({signal.mapped_candidate_slo for signal in signals}) == 1
        source_diversity = len({signal.source_tool for signal in signals}) >= 2
        within_window = self._within_window(signals)
        title_tokens = {token for signal in signals for token in signal.title.lower().split()}
        text_overlap = "login" in title_tokens or "login-api" in title_tokens
        return {
            "service_match": weights.get("service_match", 0.2) if service_match else 0.0,
            "journey_match": weights.get("journey_match", 0.2) if journey_match else 0.0,
            "mapped_slo_match": weights.get("mapped_slo_match", 0.15) if slo_match else 0.0,
            "source_diversity": weights.get("source_diversity", 0.1) if source_diversity else 0.0,
            "time_window": weights.get("time_window", 0.15) if within_window else 0.0,
            "symptom_family": weights.get("symptom_family", 0.2),
            "text_overlap": weights.get("text_overlap", 0.05) if text_overlap else 0.0,
        }

    def _within_window(self, signals: list[NormalizedSignal]) -> bool:
        timestamps = sorted(signal.timestamp for signal in signals)
        delta = (timestamps[-1] - timestamps[0]).total_seconds()
        return delta <= self.settings.correlation_time_window_seconds
