"""Tests for dataset loading and deterministic energy summary engine."""

from pathlib import Path
import pandas as pd
import pytest

from genai.config import Settings
from genai.data_summary import (
    DatasetNotFoundError,
    HouseholdNotFoundError,
    compute_energy_summary,
    load_household_dataframe,
    summarize_household,
)


def _sample_hourly_df() -> pd.DataFrame:
    timestamps = pd.date_range("2026-01-01", periods=24 * 35, freq="h")
    rows = []
    for ts in timestamps:
        # Higher usage at hour 19 and slightly higher in February
        base = 1.5 if ts.hour == 19 else 0.5
        if ts.month == 2:
            base += 0.3
        anomaly = 1 if (ts.day == 10 and ts.hour == 19 and ts.month == 1) else 0
        rows.append((ts, "TEST_HOME", base * (3.0 if anomaly else 1.0), anomaly))
    return pd.DataFrame(
        rows, columns=["timestamp", "household_id", "consumption_kwh", "anomaly_label"]
    )


def test_compute_summary_hourly_metrics():
    df = _sample_hourly_df()
    summary = compute_energy_summary(
        df=df,
        household_id="TEST_HOME",
        source_name="test_hourly.csv",
        granularity="hourly",
        is_synthetic=True,
        tariff_per_kwh=8.0,
        currency="INR",
    )
    assert summary.household_id == "TEST_HOME"
    assert summary.overall.days_with_data == 35
    assert summary.overall.total_kwh > 0
    assert summary.latest_daily_kwh is not None
    assert summary.latest_weekly_kwh is not None
    assert summary.latest_monthly_kwh is not None
    assert summary.peak_hours[0].hour == 19
    assert summary.trend_direction == "increasing"
    assert summary.month_over_month is not None
    assert summary.month_over_month.current_month == "2026-02"
    assert summary.month_over_month.previous_month == "2026-01"
    assert summary.month_over_month.current_month_complete is False  # only 4 days in Feb
    assert summary.anomaly_count == 1
    assert summary.tariff_estimate is not None
    assert summary.tariff_estimate.estimated_total_cost == round(summary.overall.total_kwh * 8.0, 2)


def test_handles_invalid_timestamps_negative_and_missing_values():
    df = pd.DataFrame(
        {
            "timestamp": ["2026-03-01 00:00:00", "invalid-ts", "2026-03-01 01:00:00", "2026-03-02 00:00:00"],
            "household_id": ["H1", "H1", "H1", "H1"],
            "consumption_kwh": [1.2, 2.0, -5.0, None],
        }
    )
    summary = compute_energy_summary(df=df, household_id="H1", granularity="hourly")
    assert summary.data_quality.invalid_timestamps_dropped == 1
    assert summary.data_quality.missing_or_zero_intervals == 2
    assert summary.overall.total_kwh == 1.2
    assert summary.overall.days_with_data == 2


def test_empty_dataset_raises_household_not_found():
    empty_df = pd.DataFrame(columns=["timestamp", "household_id", "consumption_kwh"])
    with pytest.raises(HouseholdNotFoundError):
        compute_energy_summary(df=empty_df, household_id="H1")


def test_missing_dataset_file_raises_dataset_not_found(tmp_path: Path):
    settings = Settings(AI_MOCK_MODE=True, WATTWISE_DATA_DIR=tmp_path)
    with pytest.raises(DatasetNotFoundError):
        load_household_dataframe("IN_HOME_001", settings=settings)


def test_real_member5_datasets_load_and_summarize():
    """Verify integration with Member 5's actual workspace datasets."""
    settings = Settings(AI_MOCK_MODE=True)
    synth_summary = summarize_household("IN_HOME_001", settings=settings)
    assert synth_summary.data_quality.is_synthetic is True
    assert synth_summary.overall.total_kwh > 0
    assert len(synth_summary.peak_hours) == 3

    uci_daily_summary = summarize_household(
        "UCI_HOUSEHOLD_1", dataset_source="uci_daily", settings=settings
    )
    assert uci_daily_summary.data_quality.is_synthetic is False
    assert uci_daily_summary.granularity == "daily"
    assert uci_daily_summary.peak_hours == []
    assert uci_daily_summary.overall.days_with_data > 1000
