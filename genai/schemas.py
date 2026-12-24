"""Pydantic request, response, and domain schemas for the WattWise GenAI module."""

from typing import Any, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Machine Learning Integration Schemas (Phase 10 - Member 4 readiness)
# ---------------------------------------------------------------------------


class ForecastPoint(BaseModel):
    """Single forecasted consumption point from Member 4's ML models."""

    date: str = Field(..., description="ISO date string (YYYY-MM-DD).")
    predicted_kwh: float = Field(..., ge=0.0, description="Forecasted consumption in kWh.")
    lower_bound_kwh: Optional[float] = Field(default=None, ge=0.0)
    upper_bound_kwh: Optional[float] = Field(default=None, ge=0.0)


class ForecastInput(BaseModel):
    """Optional forecast payload produced by Member 4's regression/tree models."""

    model_name: Optional[str] = Field(default=None, description="e.g., RandomForestRegressor")
    unit: str = Field(default="kWh")
    horizon_days: Optional[int] = Field(default=None, ge=1)
    confidence_level: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    points: list[ForecastPoint] = Field(default_factory=list)


class AnomalyEvent(BaseModel):
    """Single abnormal consumption event (from ML Isolation Forest or dataset label)."""

    timestamp: str
    consumption_kwh: Optional[float] = Field(default=None, ge=0.0)
    anomaly_score: Optional[float] = None
    severity: Optional[Literal["low", "medium", "high"]] = None
    reason: Optional[str] = None


class AnomalyInput(BaseModel):
    """Optional anomaly detection results from Member 4's ML pipeline."""

    model_name: Optional[str] = Field(default=None, description="e.g., IsolationForest")
    total_anomalies: Optional[int] = Field(default=None, ge=0)
    events: list[AnomalyEvent] = Field(default_factory=list)


class ClusterProfile(BaseModel):
    """Optional household consumption cluster from Member 4's K-Means model."""

    cluster_id: int | str
    cluster_label: Optional[str] = None
    description: Optional[str] = None


class MLContext(BaseModel):
    """Unified optional ML context passed from backend/ML services."""

    forecast: Optional[ForecastInput] = None
    anomalies: Optional[AnomalyInput] = None
    cluster: Optional[ClusterProfile] = None
    is_mock_ml: bool = Field(
        default=False,
        description="True when ML outputs are mock/placeholder data for testing.",
    )


# ---------------------------------------------------------------------------
# Deterministic Data Summary Schemas (Phase 3 & Phase 8)
# ---------------------------------------------------------------------------


class ConsumptionPeriodSummary(BaseModel):
    """Authoritative aggregate statistics for a household's selected period."""

    start_date: str
    end_date: str
    total_kwh: float
    average_daily_kwh: float
    min_daily_kwh: float
    max_daily_kwh: float
    highest_day: Optional[str] = None
    highest_day_kwh: Optional[float] = None
    lowest_day: Optional[str] = None
    lowest_day_kwh: Optional[float] = None
    days_with_data: int
    expected_days: int
    completeness_ratio: float


class PeakHourInfo(BaseModel):
    """Peak usage hour statistics (available when hourly data is present)."""

    hour: int = Field(..., ge=0, le=23)
    average_kwh: float
    total_kwh: float


class WeekdayWeekendComparison(BaseModel):
    """Comparison of average daily and total consumption on weekdays vs weekends."""

    weekday_avg_daily_kwh: Optional[float] = None
    weekend_avg_daily_kwh: Optional[float] = None
    weekday_total_kwh: Optional[float] = None
    weekend_total_kwh: Optional[float] = None
    difference_pct: Optional[float] = Field(
        default=None,
        description="Percentage difference of weekend avg vs weekday avg.",
    )


class MonthOverMonthChange(BaseModel):
    """Month-over-month comparison between the latest and preceding month."""

    current_month: str
    previous_month: str
    current_month_kwh: float
    previous_month_kwh: float
    change_kwh: float
    change_pct: Optional[float] = None
    current_month_complete: bool = True
    previous_month_complete: bool = True


class TariffEstimate(BaseModel):
    """Estimated electricity cost calculated deterministically from a provided tariff."""

    tariff_per_kwh: float = Field(..., gt=0.0)
    currency: str = "INR"
    estimated_total_cost: float
    estimated_daily_avg_cost: float


class DataQualityNote(BaseModel):
    """Transparency metadata about dataset source, coverage, and limitations."""

    source_dataset: str
    is_synthetic: bool
    unit: str = "kWh"
    total_records: int
    missing_or_zero_intervals: int
    invalid_timestamps_dropped: int
    coverage_pct: float
    limitations: list[str] = Field(default_factory=list)


class HouseholdEnergySummary(BaseModel):
    """Complete deterministic energy summary passed to the LLM and returned separately."""

    household_id: str
    granularity: Literal["hourly", "daily", "mixed"]
    overall: ConsumptionPeriodSummary
    latest_daily_kwh: Optional[float] = None
    latest_weekly_kwh: Optional[float] = None
    latest_monthly_kwh: Optional[float] = None
    peak_hours: list[PeakHourInfo] = Field(default_factory=list)
    weekday_vs_weekend: Optional[WeekdayWeekendComparison] = None
    trend_direction: Literal["increasing", "decreasing", "stable", "insufficient_data"]
    trend_change_pct: Optional[float] = None
    month_over_month: Optional[MonthOverMonthChange] = None
    anomaly_count: int = 0
    anomaly_events: list[AnomalyEvent] = Field(default_factory=list)
    tariff_estimate: Optional[TariffEstimate] = None
    data_quality: DataQualityNote


# ---------------------------------------------------------------------------
# API Request & Response Schemas (Phase 5, 6, 7, 9)
# ---------------------------------------------------------------------------

DatasetSourceType = Literal["auto", "uci_hourly", "uci_daily", "synthetic_indian"]


class ChatMessage(BaseModel):
    """Single turn in bounded conversation history."""

    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=3000)


class ChatRequest(BaseModel):
    """Request payload for POST /ai/chat."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "household_id": "IN_HOME_001",
                "message": "When do I consume the most electricity and why?",
                "history": [],
                "dataset_source": "auto",
                "tariff_per_kwh": 7.5,
                "currency": "INR",
            }
        }
    )

    household_id: str = Field(..., min_length=1, max_length=64)
    message: str = Field(..., min_length=1, max_length=1500)
    history: list[ChatMessage] = Field(default_factory=list)
    dataset_source: DatasetSourceType = "auto"
    start_date: Optional[str] = Field(default=None, description="Optional YYYY-MM-DD filter.")
    end_date: Optional[str] = Field(default=None, description="Optional YYYY-MM-DD filter.")
    tariff_per_kwh: Optional[float] = Field(default=None, gt=0.0)
    currency: str = Field(default="INR", min_length=1, max_length=10)
    ml_context: Optional[MLContext] = None


class ChatResponse(BaseModel):
    """Response payload for POST /ai/chat."""

    household_id: str
    answer: str
    authoritative_metrics: HouseholdEnergySummary
    ml_context_used: bool
    is_mock_ai: bool
    validation_passed: bool
    fallback_used: bool
    warnings: list[str] = Field(default_factory=list)


class RecommendationItem(BaseModel):
    """Single structured, evidence-backed energy-saving recommendation."""

    title: str
    description: str
    supporting_evidence: str
    suggested_action: str
    priority: Literal["high", "medium", "low"]
    estimated_savings_kwh_or_pct: Optional[str] = None
    savings_assumptions: Optional[str] = None


class RecommendationRequest(BaseModel):
    """Request payload for POST /ai/recommendations."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "household_id": "IN_HOME_001",
                "dataset_source": "auto",
                "tariff_per_kwh": 7.5,
                "currency": "INR",
                "household_profile": {"occupants": 4, "location": "Pune"},
                "max_recommendations": 4,
            }
        }
    )

    household_id: str = Field(..., min_length=1, max_length=64)
    dataset_source: DatasetSourceType = "auto"
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    tariff_per_kwh: Optional[float] = Field(default=None, gt=0.0)
    currency: str = Field(default="INR", min_length=1, max_length=10)
    household_profile: Optional[dict[str, Any]] = None
    ml_context: Optional[MLContext] = None
    max_recommendations: int = Field(default=5, ge=1, le=8)


class RecommendationResponse(BaseModel):
    """Response payload for POST /ai/recommendations."""

    household_id: str
    recommendations: list[RecommendationItem]
    authoritative_metrics: HouseholdEnergySummary
    is_mock_ai: bool
    validation_passed: bool
    fallback_used: bool
    warnings: list[str] = Field(default_factory=list)


class MonthlyReportRequest(BaseModel):
    """Request payload for POST /ai/monthly-report."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "household_id": "IN_HOME_001",
                "year": 2026,
                "month": 6,
                "dataset_source": "auto",
                "tariff_per_kwh": 7.5,
                "currency": "INR",
                "include_markdown": True,
            }
        }
    )

    household_id: str = Field(..., min_length=1, max_length=64)
    year: int = Field(..., ge=2000, le=2100)
    month: int = Field(..., ge=1, le=12)
    dataset_source: DatasetSourceType = "auto"
    tariff_per_kwh: Optional[float] = Field(default=None, gt=0.0)
    currency: str = Field(default="INR", min_length=1, max_length=10)
    ml_context: Optional[MLContext] = None
    include_markdown: bool = False


class MonthlyReportResponse(BaseModel):
    """Structured monthly electricity consumption report for frontend rendering."""

    household_id: str
    reporting_period: str
    executive_summary: str
    total_consumption_kwh: float
    average_daily_consumption_kwh: float
    peak_usage_periods: list[PeakHourInfo]
    consumption_trend: str
    previous_month_comparison: Optional[MonthOverMonthChange] = None
    abnormal_usage_events: list[AnomalyEvent] = Field(default_factory=list)
    future_consumption_forecast: Optional[ForecastInput] = None
    recommendations: list[RecommendationItem] = Field(default_factory=list)
    estimated_electricity_cost: Optional[TariffEstimate] = None
    data_limitations: list[str] = Field(default_factory=list)
    conclusion: str
    authoritative_metrics: HouseholdEnergySummary
    markdown_report: Optional[str] = None
    is_mock_ai: bool
    validation_passed: bool
    fallback_used: bool
    warnings: list[str] = Field(default_factory=list)


class HealthResponse(BaseModel):
    """Response payload for GET /ai/health."""

    status: Literal["ok", "degraded"]
    service: str = "wattwise-genai"
    provider: str = "google-gemini"
    mode: Literal["live", "mock"]
    gemini_configured: bool
    model: str
    datasets_available: dict[str, bool]
