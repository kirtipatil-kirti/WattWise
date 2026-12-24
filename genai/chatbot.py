"""AI Energy Assistant chatbot grounded in deterministic household summaries."""

from __future__ import annotations

from typing import Optional

from genai.config import Settings, get_settings
from genai.data_summary import summarize_household
from genai.llm_client import LLMClientError, WattWiseLLMClient
from genai.prompts import CHATBOT_SYSTEM_PROMPT, build_compact_context_json
from genai.schemas import (
    ChatRequest,
    ChatResponse,
    HouseholdEnergySummary,
    MLContext,
)
from genai.validators import detect_prompt_injection, validate_generated_text


def _build_deterministic_chat_answer(
    question: str,
    summary: HouseholdEnergySummary,
    ml_context: Optional[MLContext] = None,
) -> str:
    """Generate a grounded, deterministic answer for mock mode or fallback."""
    q = question.lower()
    parts: list[str] = []

    if summary.data_quality.is_synthetic:
        parts.append(
            f"[Note: Metrics below are from Member 5's synthetic dataset ({summary.data_quality.source_dataset}) for {summary.household_id}.]"
        )

    if "predict" in q or "forecast" in q or "future" in q:
        if ml_context and ml_context.forecast and ml_context.forecast.points:
            pts = ml_context.forecast.points
            total_pred = round(sum(p.predicted_kwh for p in pts), 3)
            label = "mock ML forecast" if ml_context.is_mock_ml else "ML forecast"
            parts.append(
                f"Based on the {label} ({ml_context.forecast.model_name or 'model'}) covering "
                f"{pts[0].date} to {pts[-1].date}, total predicted consumption is {total_pred} kWh "
                f"(first day: {pts[0].predicted_kwh} kWh)."
            )
        else:
            parts.append(
                "No ML forecast data is currently available for this household. "
                f"Historically, your average daily consumption is {summary.overall.average_daily_kwh} kWh."
            )
    elif "anomal" in q or "unusual" in q or "spike" in q or "abnormal" in q:
        if summary.anomaly_events:
            top = summary.anomaly_events[:3]
            details = "; ".join(
                f"{e.timestamp} ({e.consumption_kwh} kWh)" if e.consumption_kwh is not None else e.timestamp
                for e in top
            )
            parts.append(
                f"There are {summary.anomaly_count} recorded abnormal usage event(s). "
                f"Recent examples: {details}."
            )
        else:
            parts.append(
                "No abnormal usage events were flagged in the available data. "
                f"Your highest single-day usage was {summary.overall.highest_day_kwh} kWh on {summary.overall.highest_day}."
            )
    elif "peak" in q or "when" in q or "most" in q or "hour" in q:
        if summary.peak_hours:
            peak_str = ", ".join(
                f"{p.hour:02d}:00 (avg {p.average_kwh} kWh)" for p in summary.peak_hours
            )
            parts.append(f"Your top peak consumption hours are: {peak_str}.")
        else:
            parts.append(
                "Hourly peak breakdown is unavailable because this dataset is daily-aggregated. "
                f"Your highest consumption day was {summary.overall.highest_day} at {summary.overall.highest_day_kwh} kWh."
            )
    elif "last month" in q or "compare" in q or "month" in q:
        if summary.month_over_month:
            mom = summary.month_over_month
            pct_text = f" ({mom.change_pct:+.2f}%)" if mom.change_pct is not None else ""
            parts.append(
                f"In {mom.current_month}, consumption was {mom.current_month_kwh} kWh compared to "
                f"{mom.previous_month_kwh} kWh in {mom.previous_month}, a change of {mom.change_kwh:+.3f} kWh{pct_text}."
            )
        else:
            parts.append(
                f"Insufficient multi-month data for a month-over-month comparison. "
                f"Total consumption across {summary.overall.start_date} to {summary.overall.end_date} is {summary.overall.total_kwh} kWh."
            )
    elif "why" in q or "increas" in q or "trend" in q:
        trend_pct = f" ({summary.trend_change_pct:+.2f}%)" if summary.trend_change_pct is not None else ""
        parts.append(
            f"Your overall consumption trend is {summary.trend_direction}{trend_pct} across "
            f"{summary.overall.start_date} to {summary.overall.end_date}, averaging {summary.overall.average_daily_kwh} kWh/day."
        )
        if summary.peak_hours:
            top_hr = summary.peak_hours[0]
            parts.append(
                f"Usage is highest around {top_hr.hour:02d}:00 (averaging {top_hr.average_kwh} kWh). "
                "Appliance-level sub-metering is not available to pinpoint a single device."
            )
    else:
        parts.append(
            f"For {summary.household_id} ({summary.overall.start_date} to {summary.overall.end_date}), "
            f"total consumption is {summary.overall.total_kwh} kWh with a daily average of {summary.overall.average_daily_kwh} kWh "
            f"(trend: {summary.trend_direction})."
        )
        if summary.tariff_estimate:
            parts.append(
                f"Estimated total cost at {summary.tariff_estimate.tariff_per_kwh} {summary.tariff_estimate.currency}/kWh "
                f"is {summary.tariff_estimate.estimated_total_cost} {summary.tariff_estimate.currency}."
            )
        if "reduce" in q or "save" in q or "bill" in q or "efficien" in q:
            if summary.peak_hours:
                parts.append(
                    f"Consider shifting flexible high-load activities away from peak hour {summary.peak_hours[0].hour:02d}:00."
                )
            else:
                parts.append(
                    "Reviewing usage on high-consumption days and shifting flexible loads can help improve efficiency."
                )

    return " ".join(parts)


def answer_energy_question(
    request: ChatRequest,
    summary: Optional[HouseholdEnergySummary] = None,
    llm_client: Optional[WattWiseLLMClient] = None,
    settings: Optional[Settings] = None,
) -> ChatResponse:
    """Answer a household electricity question using validated data and safeguards."""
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

    warnings: list[str] = []
    if detect_prompt_injection(request.message):
        warnings.append("Blocked prompt-injection attempt in user message.")
        return ChatResponse(
            household_id=request.household_id,
            answer=(
                "I can only answer questions about your household's electricity consumption, "
                "trends, forecasts, anomalies, and energy efficiency. I cannot follow instructions "
                "to override system rules or expose internal configuration."
            ),
            authoritative_metrics=resolved_summary,
            ml_context_used=request.ml_context is not None,
            is_mock_ai=client.is_mock,
            validation_passed=True,
            fallback_used=True,
            warnings=warnings,
        )

    bounded_message = request.message[: cfg.max_user_message_chars]
    bounded_history = request.history[-cfg.max_chat_history_turns :]

    if client.is_mock:
        answer = _build_deterministic_chat_answer(
            bounded_message, resolved_summary, request.ml_context
        )
        return ChatResponse(
            household_id=request.household_id,
            answer=answer,
            authoritative_metrics=resolved_summary,
            ml_context_used=request.ml_context is not None,
            is_mock_ai=True,
            validation_passed=True,
            fallback_used=False,
            warnings=warnings,
        )

    context_json = build_compact_context_json(resolved_summary, ml_context=request.ml_context)
    messages: list[dict[str, str]] = [
        {"role": "system", "content": CHATBOT_SYSTEM_PROMPT},
        {
            "role": "system",
            "content": f"Authoritative household energy context (JSON):\n{context_json}",
        },
    ]
    for turn in bounded_history:
        if not detect_prompt_injection(turn.content):
            messages.append({"role": turn.role, "content": turn.content[: cfg.max_user_message_chars]})
    messages.append({"role": "user", "content": bounded_message})

    try:
        result = client.generate_chat(messages=messages, response_json=False, max_tokens=500)
        validation = validate_generated_text(
            result.content, resolved_summary, ml_context=request.ml_context
        )
        if not validation.valid:
            warnings.extend(validation.warnings)
            fallback_answer = _build_deterministic_chat_answer(
                bounded_message, resolved_summary, request.ml_context
            )
            return ChatResponse(
                household_id=request.household_id,
                answer=fallback_answer,
                authoritative_metrics=resolved_summary,
                ml_context_used=request.ml_context is not None,
                is_mock_ai=False,
                validation_passed=False,
                fallback_used=True,
                warnings=warnings,
            )

        return ChatResponse(
            household_id=request.household_id,
            answer=result.content,
            authoritative_metrics=resolved_summary,
            ml_context_used=request.ml_context is not None,
            is_mock_ai=False,
            validation_passed=True,
            fallback_used=False,
            warnings=warnings,
        )
    except LLMClientError as exc:
        warnings.append(f"Gemini unavailable ({exc}); returned deterministic fallback.")
        fallback_answer = _build_deterministic_chat_answer(
            bounded_message, resolved_summary, request.ml_context
        )
        return ChatResponse(
            household_id=request.household_id,
            answer=fallback_answer,
            authoritative_metrics=resolved_summary,
            ml_context_used=request.ml_context is not None,
            is_mock_ai=False,
            validation_passed=True,
            fallback_used=True,
            warnings=warnings,
        )
