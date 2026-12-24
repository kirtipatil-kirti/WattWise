"""Deterministic energy data summary engine built on Member 5's datasets.

All numerical metrics are computed deterministically in Python/Pandas so that
the LLM never invents consumption figures.
"""

from __future__ import annotations

import calendar
from pathlib import Path
from typing import Literal, Optional

import numpy as np
import pandas as pd

from genai.config import Settings, get_settings
from genai.schemas import (
    AnomalyEvent,
    ConsumptionPeriodSummary,
    DataQualityNote,
    DatasetSourceType,
    HouseholdEnergySummary,
    MLContext,
    MonthOverMonthChange,
    PeakHourInfo,
    TariffEstimate,
    WeekdayWeekendComparison,
)


class DatasetNotFoundError(FileNotFoundError):
    """Raised when a required dataset file is missing."""


class HouseholdNotFoundError(LookupError):
    """Raised when no records exist for the requested household or date range."""


def get_dataset_paths(data_dir: Path) -> dict[str, Path]:
    """Return paths to Member 5's processed and synthetic datasets."""
    return {
        "uci_hourly": data_dir / "processed" / "hourly_consumption.csv",
        "uci_daily": data_dir / "processed" / "daily_consumption.csv",
        "synthetic_indian": data_dir / "raw" / "synthetic_indian_households.csv",
    }


def check_datasets_available(settings: Optional[Settings] = None) -> dict[str, bool]:
    """Check which Member 5 datasets exist on disk."""
    cfg = settings or get_settings()
    paths = get_dataset_paths(cfg.data_dir)
    return {name: path.exists() for name, path in paths.items()}


def _resolve_dataset_source(
    household_id: str,
    dataset_source: DatasetSourceType,
    paths: dict[str, Path],
) -> tuple[str, Path, Literal["hourly", "daily"], bool]:
    """Resolve which CSV file to load based on household_id and preference."""
    if dataset_source == "uci_hourly":
        return "hourly_consumption.csv", paths["uci_hourly"], "hourly", False
    if dataset_source == "uci_daily":
        return "daily_consumption.csv", paths["uci_daily"], "daily", False
    if dataset_source == "synthetic_indian":
        return "synthetic_indian_households.csv", paths["synthetic_indian"], "hourly", True

    # Auto-resolution based on household_id convention in Member 5's scripts
    if household_id.startswith("IN_HOME_") and paths["synthetic_indian"].exists():
        return "synthetic_indian_households.csv", paths["synthetic_indian"], "hourly", True
    if household_id == "UCI_HOUSEHOLD_1":
        if paths["uci_hourly"].exists():
            return "hourly_consumption.csv", paths["uci_hourly"], "hourly", False
        if paths["uci_daily"].exists():
            return "daily_consumption.csv", paths["uci_daily"], "daily", False
    if paths["synthetic_indian"].exists():
        return "synthetic_indian_households.csv", paths["synthetic_indian"], "hourly", True
    if paths["uci_hourly"].exists():
        return "hourly_consumption.csv", paths["uci_hourly"], "hourly", False
    return "daily_consumption.csv", paths["uci_daily"], "daily", False


def load_household_dataframe(
    household_id: str,
    dataset_source: DatasetSourceType = "auto",
    settings: Optional[Settings] = None,
) -> tuple[pd.DataFrame, str, Literal["hourly", "daily"], bool]:
    """Load and filter a household's consumption DataFrame from Member 5's CSVs."""
    cfg = settings or get_settings()
    paths = get_dataset_paths(cfg.data_dir)
    source_name, path, granularity, is_synthetic = _resolve_dataset_source(
        household_id, dataset_source, paths
    )
    if not path.exists():
        raise DatasetNotFoundError(
            f"Dataset '{source_name}' not found at {path}. "
            "Run Member 5's ETL pipeline or synthetic data generator first."
        )

    df = pd.read_csv(path)
    if "household_id" not in df.columns or "timestamp" not in df.columns or "consumption_kwh" not in df.columns:
        raise ValueError(
            f"Dataset '{source_name}' does not match Member 5 schema "
            "(expected timestamp, household_id, consumption_kwh)."
        )

    df["household_id"] = df["household_id"].astype("string").str.strip()
    filtered = df[df["household_id"] == household_id].copy()
    if filtered.empty:
        raise HouseholdNotFoundError(
            f"No records found for household_id='{household_id}' in {source_name}."
        )
    return filtered, source_name, granularity, is_synthetic


def compute_energy_summary(
    df: pd.DataFrame,
    household_id: str,
    source_name: str = "custom_dataframe",
    granularity: Literal["hourly", "daily", "mixed"] = "hourly",
    is_synthetic: bool = False,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    tariff_per_kwh: Optional[float] = None,
    currency: str = "INR",
    ml_context: Optional[MLContext] = None,
) -> HouseholdEnergySummary:
    """Deterministically compute all energy consumption metrics from a DataFrame."""
    if df is None or df.empty:
        raise HouseholdNotFoundError(f"Empty dataset for household '{household_id}'.")

    working = df.copy()
    working["timestamp"] = pd.to_datetime(working["timestamp"], errors="coerce")
    invalid_ts_count = int(working["timestamp"].isna().sum())
    working = working.dropna(subset=["timestamp"])

    working["consumption_kwh"] = pd.to_numeric(working["consumption_kwh"], errors="coerce")
    # Treat negative values as invalid missing readings rather than negative usage
    working.loc[working["consumption_kwh"] < 0, "consumption_kwh"] = np.nan

    if start_date:
        start_ts = pd.to_datetime(start_date, errors="coerce")
        if pd.isna(start_ts):
            raise ValueError(f"Invalid start_date '{start_date}'. Expected YYYY-MM-DD.")
        working = working[working["timestamp"] >= start_ts]
    if end_date:
        end_ts = pd.to_datetime(end_date, errors="coerce")
        if pd.isna(end_ts):
            raise ValueError(f"Invalid end_date '{end_date}'. Expected YYYY-MM-DD.")
        # Include the full end_date day
        working = working[working["timestamp"] < end_ts + pd.Timedelta(days=1)]

    if working.empty:
        raise HouseholdNotFoundError(
            f"No valid records for household '{household_id}' in the requested date range."
        )

    working = working.sort_values("timestamp").reset_index(drop=True)
    missing_or_zero = int(
        (working["consumption_kwh"].isna() | (working["consumption_kwh"] == 0)).sum()
    )
    working["consumption_kwh"] = working["consumption_kwh"].fillna(0.0)

    # Daily aggregation (kWh/day)
    working["date"] = working["timestamp"].dt.date
    daily_series = working.groupby("date")["consumption_kwh"].sum().sort_index()

    days_with_data = int(len(daily_series))
    min_date = daily_series.index.min()
    max_date = daily_series.index.max()
    expected_days = max(1, (max_date - min_date).days + 1)
    completeness_ratio = round(min(1.0, days_with_data / expected_days), 4)

    total_kwh = round(float(daily_series.sum()), 3)
    avg_daily_kwh = round(float(daily_series.mean()), 3)
    min_daily_kwh = round(float(daily_series.min()), 3)
    max_daily_kwh = round(float(daily_series.max()), 3)
    highest_day = str(daily_series.idxmax())
    lowest_day = str(daily_series.idxmin())

    overall = ConsumptionPeriodSummary(
        start_date=str(min_date),
        end_date=str(max_date),
        total_kwh=total_kwh,
        average_daily_kwh=avg_daily_kwh,
        min_daily_kwh=min_daily_kwh,
        max_daily_kwh=max_daily_kwh,
        highest_day=highest_day,
        highest_day_kwh=max_daily_kwh,
        lowest_day=lowest_day,
        lowest_day_kwh=min_daily_kwh,
        days_with_data=days_with_data,
        expected_days=expected_days,
        completeness_ratio=completeness_ratio,
    )

    latest_daily_kwh = round(float(daily_series.iloc[-1]), 3)
    latest_weekly_kwh = round(float(daily_series.tail(7).sum()), 3)

    # Latest calendar month total
    daily_dt = pd.Series(daily_series.values, index=pd.to_datetime(daily_series.index))
    monthly_totals = daily_dt.resample("ME").sum()
    latest_monthly_kwh = (
        round(float(monthly_totals.iloc[-1]), 3) if len(monthly_totals) > 0 else None
    )

    # Peak hours (only meaningful when hourly granularity is available)
    peak_hours: list[PeakHourInfo] = []
    if granularity == "hourly":
        working["hour"] = working["timestamp"].dt.hour
        hour_stats = (
            working.groupby("hour")["consumption_kwh"]
            .agg(["mean", "sum"])
            .sort_values("mean", ascending=False)
            .head(3)
        )
        for hr, row in hour_stats.iterrows():
            peak_hours.append(
                PeakHourInfo(
                    hour=int(hr),
                    average_kwh=round(float(row["mean"]), 3),
                    total_kwh=round(float(row["sum"]), 3),
                )
            )

    # Weekday vs Weekend comparison
    daily_idx = pd.to_datetime(daily_series.index)
    is_weekend = daily_idx.dayofweek >= 5
    weekday_vals = daily_series.values[~is_weekend]
    weekend_vals = daily_series.values[is_weekend]
    weekday_avg = round(float(weekday_vals.mean()), 3) if len(weekday_vals) > 0 else None
    weekend_avg = round(float(weekend_vals.mean()), 3) if len(weekend_vals) > 0 else None
    weekday_total = round(float(weekday_vals.sum()), 3) if len(weekday_vals) > 0 else None
    weekend_total = round(float(weekend_vals.sum()), 3) if len(weekend_vals) > 0 else None
    diff_pct: Optional[float] = None
    if weekday_avg is not None and weekend_avg is not None and weekday_avg > 0:
        diff_pct = round(((weekend_avg - weekday_avg) / weekday_avg) * 100.0, 2)

    weekday_vs_weekend = WeekdayWeekendComparison(
        weekday_avg_daily_kwh=weekday_avg,
        weekend_avg_daily_kwh=weekend_avg,
        weekday_total_kwh=weekday_total,
        weekend_total_kwh=weekend_total,
        difference_pct=diff_pct,
    )

    # Consumption trend (second half vs first half of daily series)
    trend_direction: Literal["increasing", "decreasing", "stable", "insufficient_data"]
    trend_change_pct: Optional[float] = None
    if len(daily_series) < 4:
        trend_direction = "insufficient_data"
    else:
        mid = len(daily_series) // 2
        first_half_avg = float(daily_series.iloc[:mid].mean())
        second_half_avg = float(daily_series.iloc[mid:].mean())
        if first_half_avg > 0:
            pct = ((second_half_avg - first_half_avg) / first_half_avg) * 100.0
            trend_change_pct = round(pct, 2)
            if pct > 5.0:
                trend_direction = "increasing"
            elif pct < -5.0:
                trend_direction = "decreasing"
            else:
                trend_direction = "stable"
        else:
            trend_direction = "stable" if second_half_avg == 0 else "increasing"

    # Month-over-month comparison
    month_over_month: Optional[MonthOverMonthChange] = None
    if len(monthly_totals) >= 2:
        curr_ts = monthly_totals.index[-1]
        prev_ts = monthly_totals.index[-2]
        curr_val = round(float(monthly_totals.iloc[-1]), 3)
        prev_val = round(float(monthly_totals.iloc[-2]), 3)
        change_kwh = round(curr_val - prev_val, 3)
        change_pct = round((change_kwh / prev_val) * 100.0, 2) if prev_val > 0 else None

        curr_days_in_month = calendar.monthrange(curr_ts.year, curr_ts.month)[1]
        prev_days_in_month = calendar.monthrange(prev_ts.year, prev_ts.month)[1]
        curr_days_present = int((daily_dt.index.to_period("M") == curr_ts.to_period("M")).sum())
        prev_days_present = int((daily_dt.index.to_period("M") == prev_ts.to_period("M")).sum())

        month_over_month = MonthOverMonthChange(
            current_month=curr_ts.strftime("%Y-%m"),
            previous_month=prev_ts.strftime("%Y-%m"),
            current_month_kwh=curr_val,
            previous_month_kwh=prev_val,
            change_kwh=change_kwh,
            change_pct=change_pct,
            current_month_complete=curr_days_present >= curr_days_in_month,
            previous_month_complete=prev_days_present >= prev_days_in_month,
        )

    # Anomaly events: combine dataset anomaly_label (if present) and ML anomalies (if passed)
    anomaly_events: list[AnomalyEvent] = []
    if "anomaly_label" in working.columns:
        flagged = working[working["anomaly_label"] == 1]
        for _, row in flagged.tail(15).iterrows():
            anomaly_events.append(
                AnomalyEvent(
                    timestamp=row["timestamp"].strftime("%Y-%m-%d %H:%M:%S"),
                    consumption_kwh=round(float(row["consumption_kwh"]), 3),
                    severity="high",
                    reason="Flagged by synthetic dataset anomaly_label=1",
                )
            )
    if ml_context and ml_context.anomalies and ml_context.anomalies.events:
        for ev in ml_context.anomalies.events[:15]:
            anomaly_events.append(ev)

    # Tariff estimate (only if explicitly provided)
    tariff_estimate: Optional[TariffEstimate] = None
    if tariff_per_kwh is not None and tariff_per_kwh > 0:
        tariff_estimate = TariffEstimate(
            tariff_per_kwh=round(float(tariff_per_kwh), 4),
            currency=currency,
            estimated_total_cost=round(total_kwh * tariff_per_kwh, 2),
            estimated_daily_avg_cost=round(avg_daily_kwh * tariff_per_kwh, 2),
        )

    # Data limitations & coverage notes
    limitations: list[str] = []
    if is_synthetic:
        limitations.append(
            "Data comes from Member 5's synthetic Indian household dataset, not live smart-meter readings."
        )
    if granularity == "daily":
        limitations.append(
            "Dataset is daily-aggregated; hourly peak usage periods cannot be computed."
        )
    if invalid_ts_count > 0:
        limitations.append(f"{invalid_ts_count} record(s) had invalid timestamps and were excluded.")
    if missing_or_zero > 0:
        limitations.append(
            f"{missing_or_zero} interval(s) had missing or zero consumption values."
        )
    if completeness_ratio < 1.0:
        limitations.append(
            f"Date coverage is {round(completeness_ratio * 100, 1)}% ({days_with_data}/{expected_days} days)."
        )
    if month_over_month and (
        not month_over_month.current_month_complete
        or not month_over_month.previous_month_complete
    ):
        limitations.append(
            "Month-over-month comparison includes at least one incomplete calendar month."
        )
    limitations.append(
        "No appliance-level sub-metering is present in the summary schema; individual appliance causes cannot be verified."
    )

    coverage_pct = round(completeness_ratio * 100.0, 2)
    data_quality = DataQualityNote(
        source_dataset=source_name,
        is_synthetic=is_synthetic,
        unit="kWh",
        total_records=int(len(working)),
        missing_or_zero_intervals=missing_or_zero,
        invalid_timestamps_dropped=invalid_ts_count,
        coverage_pct=coverage_pct,
        limitations=limitations,
    )

    return HouseholdEnergySummary(
        household_id=household_id,
        granularity=granularity,
        overall=overall,
        latest_daily_kwh=latest_daily_kwh,
        latest_weekly_kwh=latest_weekly_kwh,
        latest_monthly_kwh=latest_monthly_kwh,
        peak_hours=peak_hours,
        weekday_vs_weekend=weekday_vs_weekend,
        trend_direction=trend_direction,
        trend_change_pct=trend_change_pct,
        month_over_month=month_over_month,
        anomaly_count=len(anomaly_events),
        anomaly_events=anomaly_events,
        tariff_estimate=tariff_estimate,
        data_quality=data_quality,
    )


def summarize_household(
    household_id: str,
    dataset_source: DatasetSourceType = "auto",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    tariff_per_kwh: Optional[float] = None,
    currency: str = "INR",
    ml_context: Optional[MLContext] = None,
    settings: Optional[Settings] = None,
) -> HouseholdEnergySummary:
    """Load Member 5's dataset for a household and return its deterministic summary."""
    df, source_name, granularity, is_synthetic = load_household_dataframe(
        household_id=household_id,
        dataset_source=dataset_source,
        settings=settings,
    )
    return compute_energy_summary(
        df=df,
        household_id=household_id,
        source_name=source_name,
        granularity=granularity,
        is_synthetic=is_synthetic,
        start_date=start_date,
        end_date=end_date,
        tariff_per_kwh=tariff_per_kwh,
        currency=currency,
        ml_context=ml_context,
    )
