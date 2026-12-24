"""Personalized energy-saving recommendation engine grounded in consumption patterns."""

from __future__ import annotations

from typing import Any, Optional

from genai.config import Settings, get_settings
from genai.data_summary import summarize_household
from genai.llm_client import LLMClientError, WattWiseLLMClient
from genai.prompts import RECOMMENDATIONS_SYSTEM_PROMPT, build_compact_context_json
from genai.schemas import (
    HouseholdEnergySummary,
    MLContext,
    RecommendationItem,
    RecommendationRequest,
    RecommendationResponse,
)
from genai.validators import sanitize_profile_dict, validate_generated_text


def build_deterministic_recommendations(
    summary: HouseholdEnergySummary,
    ml_context: Optional[MLContext] = None,
    household_profile: Optional[dict[str, Any]] = None,
    max_recommendations: int = 5,
) -> list[RecommendationItem]:
    """Generate evidence-backed recommendations deterministically from summary metrics."""
    recs: list[RecommendationItem] = []

    if summary.peak_hours:
        top = summary.peak_hours[0]
        recs.append(
            RecommendationItem(
                title="Shift Flexible Loads Away from Peak Hour",
                description=(
                    f"Your highest average hourly electricity usage occurs around {top.hour:02d}:00 "
                    f"({top.average_kwh} kWh average)."
                ),
                supporting_evidence=(
                    f"Peak hour {top.hour:02d}:00 averages {top.average_kwh} kWh "
                    f"(total {top.total_kwh} kWh across the period)."
                ),
                suggested_action=(
                    f"Schedule deferrable high-load chores outside {top.hour:02d}:00–{(top.hour + 1) % 24:02d}:00 "
                    "to flatten peak demand."
                ),
                priority="high",
                estimated_savings_kwh_or_pct=None,
                savings_assumptions=None,
            )
        )

    if summary.trend_direction == "increasing" and summary.trend_change_pct is not None:
        recs.append(
            RecommendationItem(
                title="Address Upward Consumption Trend",
                description=(
                    f"Your daily electricity usage increased by {summary.trend_change_pct}% "
                    "in the second half of the selected period."
                ),
                supporting_evidence=(
                    f"Trend is 'increasing' ({summary.trend_change_pct:+.2f}%), with an overall "
                    f"daily average of {summary.overall.average_daily_kwh} kWh."
                ),
                suggested_action=(
                    "Audit recent schedule or occupancy changes and monitor daily totals weekly "
                    "against your baseline average."
                ),
                priority="high",
                estimated_savings_kwh_or_pct=None,
                savings_assumptions=None,
            )
        )

    if summary.anomaly_count > 0:
        first_ev = summary.anomaly_events[0]
        recs.append(
            RecommendationItem(
                title="Investigate Abnormal Usage Spikes",
                description=(
                    f"{summary.anomaly_count} abnormal usage event(s) were detected, "
                    f"including {first_ev.timestamp}."
                ),
                supporting_evidence=(
                    f"Anomaly count: {summary.anomaly_count}; example reading at {first_ev.timestamp}"
                    + (f" ({first_ev.consumption_kwh} kWh)." if first_ev.consumption_kwh is not None else ".")
                ),
                suggested_action=(
                    "Check what unusual activity or equipment operation occurred during the flagged timestamps."
                ),
                priority="high",
                estimated_savings_kwh_or_pct=None,
                savings_assumptions=None,
            )
        )

    if (
        summary.weekday_vs_weekend
        and summary.weekday_vs_weekend.difference_pct is not None
        and abs(summary.weekday_vs_weekend.difference_pct) >= 10.0
    ):
        ww = summary.weekday_vs_weekend
        higher_side = "weekends" if ww.difference_pct > 0 else "weekdays"
        recs.append(
            RecommendationItem(
                title=f"Optimize {higher_side.capitalize()} Energy Routine",
                description=(
                    f"Average daily usage differs by {ww.difference_pct:+.2f}% between weekdays "
                    f"({ww.weekday_avg_daily_kwh} kWh) and weekends ({ww.weekend_avg_daily_kwh} kWh)."
                ),
                supporting_evidence=(
                    f"Weekday avg: {ww.weekday_avg_daily_kwh} kWh/day vs Weekend avg: {ww.weekend_avg_daily_kwh} kWh/day."
                ),
                suggested_action=(
                    f"Review standby loads and daytime usage patterns on {higher_side} to bring them closer to your lower-usage days."
                ),
                priority="medium",
                estimated_savings_kwh_or_pct=None,
                savings_assumptions=None,
            )
        )

    if summary.overall.highest_day and summary.overall.highest_day_kwh is not None:
        recs.append(
            RecommendationItem(
                title="Review High-Consumption Day Drivers",
                description=(
                    f"Your peak day ({summary.overall.highest_day}) reached {summary.overall.highest_day_kwh} kWh "
                    f"compared to your {summary.overall.average_daily_kwh} kWh daily average."
                ),
                supporting_evidence=(
                    f"Max daily: {summary.overall.highest_day_kwh} kWh on {summary.overall.highest_day}; "
                    f"Min daily: {summary.overall.lowest_day_kwh} kWh on {summary.overall.lowest_day}."
                ),
                suggested_action=(
                    "Set a daily consumption alert threshold near your daily average to catch high-usage days early."
                ),
                priority="medium",
                estimated_savings_kwh_or_pct=None,
                savings_assumptions=None,
            )
        )

    if ml_context and ml_context.forecast and ml_context.forecast.points:
        pts = ml_context.forecast.points
        avg_fc = round(sum(p.predicted_kwh for p in pts) / len(pts), 3)
        recs.append(
            RecommendationItem(
                title="Prepare for Forecasted Demand",
                description=(
                    f"Upcoming ML forecast averages {avg_fc} kWh/day over the next {len(pts)} day(s)."
                ),
                supporting_evidence=(
                    f"Forecast ({ml_context.forecast.model_name or 'ML model'}) from {pts[0].date} to {pts[-1].date}."
                ),
                suggested_action=(
                    "Pre-plan high-draw household tasks on lower-demand hours to keep forecasted bills predictable."
                ),
                priority="low",
                estimated_savings_kwh_or_pct=None,
                savings_assumptions=None,
            )
        )

    if household_profile and len(recs) < max_recommendations:
        recs.append(
            RecommendationItem(
                title="Align Efficiency Habits with Household Profile",
                description="Tailor daily standby power-down routines to your household occupancy.",
                supporting_evidence=(
                    f"Baseline average is {summary.overall.average_daily_kwh} kWh/day "
                    f"with provided profile keys: {', '.join(sorted(household_profile.keys()))}."
                ),
                suggested_action="Turn off non-essential standby circuits overnight and when rooms are unoccupied.",
                priority="low",
                estimated_savings_kwh_or_pct=None,
                savings_assumptions=None,
            )
        )

    return recs[:max_recommendations]


def generate_recommendations(
    request: RecommendationRequest,
    summary: Optional[HouseholdEnergySummary] = None,
    llm_client: Optional[WattWiseLLMClient] = None,
    settings: Optional[Settings] = None,
) -> RecommendationResponse:
    """Generate personalized energy-saving recommendations with AI safeguards."""
    cfg = settings or get_settings()
    client = llm_client or WattWiseLLMClient(settings=cfg)

    resolved_summary = summary or summarize_household(
        household_id=request.household_id,
        dataset_source=request.dataset_source,
        start_date=request.start_date,
        end_date=request.end_date,
        tariff_per_kwh=request.tariff_per_kwh,
        currency=request.currency,
        ml_context=request.ml_context,
        settings=cfg,
    )
    clean_profile = sanitize_profile_dict(request.household_profile)
    warnings: list[str] = []

    if client.is_mock:
        recs = build_deterministic_recommendations(
            resolved_summary,
            ml_context=request.ml_context,
            household_profile=clean_profile,
            max_recommendations=request.max_recommendations,
        )
        return RecommendationResponse(
            household_id=request.household_id,
            recommendations=recs,
            authoritative_metrics=resolved_summary,
            is_mock_ai=True,
            validation_passed=True,
            fallback_used=False,
            warnings=warnings,
        )

    context_json = build_compact_context_json(
        resolved_summary, ml_context=request.ml_context, household_profile=clean_profile
    )
    messages = [
        {"role": "system", "content": RECOMMENDATIONS_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Generate up to {request.max_recommendations} personalized recommendations "
                f"from this authoritative JSON context:\n{context_json}"
            ),
        },
    ]

    try:
        result = client.generate_chat(messages=messages, response_json=True, max_tokens=900)
        raw_items = (result.parsed_json or {}).get("recommendations", [])
        if not isinstance(raw_items, list) or not raw_items:
            raise LLMClientError("LLM returned empty or malformed recommendations list.")

        parsed_recs = [RecommendationItem.model_validate(item) for item in raw_items[: request.max_recommendations]]
        combined_text = " ".join(
            f"{r.title} {r.description} {r.supporting_evidence} {r.suggested_action} {r.estimated_savings_kwh_or_pct or ''}"
            for r in parsed_recs
        )
        validation = validate_generated_text(
            combined_text, resolved_summary, ml_context=request.ml_context
        )
        if not validation.valid:
            warnings.extend(validation.warnings)
            fallback_recs = build_deterministic_recommendations(
                resolved_summary,
                ml_context=request.ml_context,
                household_profile=clean_profile,
                max_recommendations=request.max_recommendations,
            )
            return RecommendationResponse(
                household_id=request.household_id,
                recommendations=fallback_recs,
                authoritative_metrics=resolved_summary,
                is_mock_ai=False,
                validation_passed=False,
                fallback_used=True,
                warnings=warnings,
            )

        return RecommendationResponse(
            household_id=request.household_id,
            recommendations=parsed_recs,
            authoritative_metrics=resolved_summary,
            is_mock_ai=False,
            validation_passed=True,
            fallback_used=False,
            warnings=warnings,
        )
    except (LLMClientError, Exception) as exc:
        warnings.append(f"Gemini recommendation generation failed ({exc}); used deterministic fallback.")
        fallback_recs = build_deterministic_recommendations(
            resolved_summary,
            ml_context=request.ml_context,
            household_profile=clean_profile,
            max_recommendations=request.max_recommendations,
        )
        return RecommendationResponse(
            household_id=request.household_id,
            recommendations=fallback_recs,
            authoritative_metrics=resolved_summary,
            is_mock_ai=False,
            validation_passed=True,
            fallback_used=True,
            warnings=warnings,
        )
