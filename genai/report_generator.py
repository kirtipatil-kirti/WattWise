"""Automated monthly energy report generator with structured JSON & Markdown export."""

from __future__ import annotations

import calendar
from typing import Optional

from genai.config import Settings, get_settings
from genai.data_summary import (
    compute_energy_summary,
    load_household_dataframe,
)
from genai.llm_client import LLMClientError, WattWiseLLMClient
from genai.prompts import REPORT_SYSTEM_PROMPT, build_compact_context_json
from genai.recommendations import build_deterministic_recommendations
from genai.schemas import (
    HouseholdEnergySummary,
    MonthlyReportRequest,
    MonthlyReportResponse,
)
from genai.validators import validate_generated_text


def _build_deterministic_narratives(summary: HouseholdEnergySummary, period: str) -> tuple[str, str, str]:
    """Build deterministic executive_summary, consumption_trend, and conclusion."""
    synth_note = " (synthetic dataset)" if summary.data_quality.is_synthetic else ""
    exec_summary = (
        f"For {period}, household {summary.household_id}{synth_note} consumed a total of "
        f"{summary.overall.total_kwh} kWh across {summary.overall.days_with_data} recorded day(s), "
        f"averaging {summary.overall.average_daily_kwh} kWh/day."
    )
    if summary.peak_hours:
        top = summary.peak_hours[0]
        exec_summary += f" Peak usage occurred around {top.hour:02d}:00 (avg {top.average_kwh} kWh)."

    if summary.month_over_month:
        mom = summary.month_over_month
        pct_str = f" ({mom.change_pct:+.2f}%)" if mom.change_pct is not None else ""
        trend_text = (
            f"Within-period trend is {summary.trend_direction}. Compared with {mom.previous_month} "
            f"({mom.previous_month_kwh} kWh), {mom.current_month} ({mom.current_month_kwh} kWh) "
            f"changed by {mom.change_kwh:+.3f} kWh{pct_str}."
        )
    else:
        trend_text = (
            f"Within-period consumption trend is {summary.trend_direction}. "
            "Previous month comparison is unavailable for this reporting window."
        )

    conclusion = (
        f"Overall daily usage ranged between {summary.overall.min_daily_kwh} kWh and "
        f"{summary.overall.max_daily_kwh} kWh. Applying the peak-shifting and monitoring "
        "recommendations above can help manage future electricity demand."
    )
    return exec_summary, trend_text, conclusion


def _render_markdown_report(report: MonthlyReportResponse) -> str:
    """Render a clean Markdown version of the structured monthly report."""
    lines = [
        f"# WattWise Monthly Energy Report – {report.household_id} ({report.reporting_period})",
        "",
        "## Executive Summary",
        report.executive_summary,
        "",
        "## Key Metrics",
        f"- **Total Consumption:** {report.total_consumption_kwh} kWh",
        f"- **Average Daily Consumption:** {report.average_daily_consumption_kwh} kWh/day",
        f"- **Trend:** {report.consumption_trend}",
    ]
    if report.estimated_electricity_cost:
        cost = report.estimated_electricity_cost
        lines.append(
            f"- **Estimated Cost:** {cost.estimated_total_cost} {cost.currency} "
            f"(at {cost.tariff_per_kwh} {cost.currency}/kWh)"
        )
    if report.peak_usage_periods:
        peaks = ", ".join(f"{p.hour:02d}:00 ({p.average_kwh} kWh avg)" for p in report.peak_usage_periods)
        lines.append(f"- **Peak Usage Periods:** {peaks}")
    if report.recommendations:
        lines.extend(["", "## Recommendations"])
        for rec in report.recommendations:
            lines.append(f"- **{rec.title} ({rec.priority.upper()}):** {rec.suggested_action}")
    if report.data_limitations:
        lines.extend(["", "## Data Limitations"])
        for lim in report.data_limitations:
            lines.append(f"- {lim}")
    lines.extend(["", "## Conclusion", report.conclusion])
    return "\n".join(lines)


def generate_monthly_report(
    request: MonthlyReportRequest,
    summary: Optional[HouseholdEnergySummary] = None,
    llm_client: Optional[WattWiseLLMClient] = None,
    settings: Optional[Settings] = None,
) -> MonthlyReportResponse:
    """Generate a structured monthly electricity report with deterministic metrics."""
    cfg = settings or get_settings()
    client = llm_client or WattWiseLLMClient(settings=cfg)

    reporting_period = f"{request.year:04d}-{request.month:02d}"
    last_day = calendar.monthrange(request.year, request.month)[1]
    month_start = f"{request.year:04d}-{request.month:02d}-01"
    month_end = f"{request.year:04d}-{request.month:02d}-{last_day:02d}"

    # Compute previous month window so month-over-month comparison is available when data exists
    prev_year, prev_month = (request.year - 1, 12) if request.month == 1 else (request.year, request.month - 1)
    prev_start = f"{prev_year:04d}-{prev_month:02d}-01"

    if summary is not None:
        month_summary = summary
        mom_comparison = summary.month_over_month
    else:
        df, source_name, granularity, is_synthetic = load_household_dataframe(
            household_id=request.household_id,
            dataset_source=request.dataset_source,
            settings=cfg,
        )
        month_summary = compute_energy_summary(
            df=df,
            household_id=request.household_id,
            source_name=source_name,
            granularity=granularity,
            is_synthetic=is_synthetic,
            start_date=month_start,
            end_date=month_end,
            tariff_per_kwh=request.tariff_per_kwh,
            currency=request.currency,
            ml_context=request.ml_context,
        )
        # Compute two-month summary solely to extract previous_month_comparison if data exists
        try:
            two_month_summary = compute_energy_summary(
                df=df,
                household_id=request.household_id,
                source_name=source_name,
                granularity=granularity,
                is_synthetic=is_synthetic,
                start_date=prev_start,
                end_date=month_end,
                tariff_per_kwh=request.tariff_per_kwh,
                currency=request.currency,
                ml_context=request.ml_context,
            )
            mom_comparison = (
                two_month_summary.month_over_month
                if two_month_summary.month_over_month
                and two_month_summary.month_over_month.current_month == reporting_period
                else None
            )
        except Exception:
            mom_comparison = None

    if mom_comparison is not None:
        month_summary = month_summary.model_copy(update={"month_over_month": mom_comparison})

    recs = build_deterministic_recommendations(
        month_summary, ml_context=request.ml_context, max_recommendations=4
    )
    warnings: list[str] = []
    validation_passed = True
    fallback_used = False

    if client.is_mock:
        exec_summary, trend_text, conclusion = _build_deterministic_narratives(
            month_summary, reporting_period
        )
    else:
        context_json = build_compact_context_json(month_summary, ml_context=request.ml_context)
        messages = [
            {"role": "system", "content": REPORT_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Write the narrative JSON for reporting period {reporting_period} "
                    f"using this authoritative context:\n{context_json}"
                ),
            },
        ]
        try:
            result = client.generate_chat(messages=messages, response_json=True, max_tokens=700)
            parsed = result.parsed_json or {}
            exec_summary = str(parsed.get("executive_summary", "")).strip()
            trend_text = str(parsed.get("consumption_trend", "")).strip()
            conclusion = str(parsed.get("conclusion", "")).strip()

            combined = f"{exec_summary} {trend_text} {conclusion}"
            validation = validate_generated_text(
                combined, month_summary, ml_context=request.ml_context
            )
            if not (exec_summary and trend_text and conclusion) or not validation.valid:
                warnings.extend(validation.warnings or ["Incomplete LLM report JSON; used fallback."])
                exec_summary, trend_text, conclusion = _build_deterministic_narratives(
                    month_summary, reporting_period
                )
                validation_passed = False
                fallback_used = True
        except LLMClientError as exc:
            warnings.append(f"Gemini unavailable ({exc}); used deterministic fallback.")
            exec_summary, trend_text, conclusion = _build_deterministic_narratives(
                month_summary, reporting_period
            )
            fallback_used = True

    response = MonthlyReportResponse(
        household_id=request.household_id,
        reporting_period=reporting_period,
        executive_summary=exec_summary,
        total_consumption_kwh=month_summary.overall.total_kwh,
        average_daily_consumption_kwh=month_summary.overall.average_daily_kwh,
        peak_usage_periods=month_summary.peak_hours,
        consumption_trend=trend_text,
        previous_month_comparison=mom_comparison,
        abnormal_usage_events=month_summary.anomaly_events,
        future_consumption_forecast=request.ml_context.forecast if request.ml_context else None,
        recommendations=recs,
        estimated_electricity_cost=month_summary.tariff_estimate,
        data_limitations=month_summary.data_quality.limitations,
        conclusion=conclusion,
        authoritative_metrics=month_summary,
        is_mock_ai=client.is_mock,
        validation_passed=validation_passed,
        fallback_used=fallback_used,
        warnings=warnings,
    )
    if request.include_markdown:
        response.markdown_report = _render_markdown_report(response)
    return response
