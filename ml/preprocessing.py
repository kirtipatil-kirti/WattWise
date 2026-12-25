
import pandas as pd
from pathlib import Path

# Project directory
BASE_DIR = Path(__file__).resolve().parents[1]

# Dataset paths
hourly_path = BASE_DIR / "data" / "processed" / "hourly_consumption.csv"

synthetic_path = BASE_DIR / "data" / "raw" / "synthetic_indian_households.csv"

# Load datasets
hourly_df = pd.read_csv(hourly_path)
synthetic_df = pd.read_csv(synthetic_path)

# Convert timestamps
hourly_df["timestamp"] = pd.to_datetime(hourly_df["timestamp"])
synthetic_df["timestamp"] = pd.to_datetime(synthetic_df["timestamp"])

# Display hourly dataset information
print("\n===== HOURLY DATASET =====")
print(hourly_df.head())
print("\nShape:", hourly_df.shape)
print("\nColumns:", hourly_df.columns.tolist())
print("\nMissing values:\n", hourly_df.isnull().sum())
print("\nStatistical Summary:\n", hourly_df.describe())

# Display synthetic dataset information
print("\n===== SYNTHETIC DATASET =====")
print(synthetic_df.head())
print("\nShape:", synthetic_df.shape)
print("\nColumns:", synthetic_df.columns.tolist())
print("\nMissing values:\n", synthetic_df.isnull().sum())
print("\nAnomaly distribution:\n")
print(synthetic_df["anomaly_label"].value_counts())

print("\nDataset inspection completed!")
