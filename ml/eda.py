
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# Project directory
BASE_DIR = Path(__file__).resolve().parents[1]

# Load datasets
hourly_path = BASE_DIR / "data" / "processed" / "hourly_consumption.csv"
synthetic_path = BASE_DIR / "data" / "raw" / "synthetic_indian_households.csv"

df = pd.read_csv(hourly_path)
synthetic = pd.read_csv(synthetic_path)

# Convert timestamps
df["timestamp"] = pd.to_datetime(df["timestamp"])
synthetic["timestamp"] = pd.to_datetime(synthetic["timestamp"])

# Create time-based features
df["hour"] = df["timestamp"].dt.hour
df["day"] = df["timestamp"].dt.day
df["month"] = df["timestamp"].dt.month

synthetic["hour"] = synthetic["timestamp"].dt.hour

# Create output folder
output_dir = BASE_DIR / "ml" / "eda_plots"
output_dir.mkdir(exist_ok=True)

sns.set_theme(style="whitegrid")

# 1. Electricity consumption over time
plt.figure(figsize=(12, 5))
plt.plot(df["timestamp"], df["consumption_kwh"])
plt.title("Hourly Electricity Consumption Over Time")
plt.xlabel("Date")
plt.ylabel("Consumption (kWh)")
plt.tight_layout()
plt.savefig(output_dir / "consumption_over_time.png")
plt.show()

# 2. Average consumption by hour
hourly_avg = df.groupby("hour")["consumption_kwh"].mean()

plt.figure(figsize=(10, 5))
hourly_avg.plot(kind="bar")
plt.title("Average Electricity Consumption by Hour")
plt.xlabel("Hour of Day")
plt.ylabel("Average Consumption (kWh)")
plt.tight_layout()
plt.savefig(output_dir / "hourly_pattern.png")
plt.show()

# 3. Consumption distribution
plt.figure(figsize=(10, 5))
sns.histplot(df["consumption_kwh"], bins=40, kde=True)
plt.title("Electricity Consumption Distribution")
plt.xlabel("Consumption (kWh)")
plt.tight_layout()
plt.savefig(output_dir / "consumption_distribution.png")
plt.show()

# 4. Normal vs abnormal consumption
plt.figure(figsize=(8, 5))
sns.boxplot(
    data=synthetic,
    x="anomaly_label",
    y="consumption_kwh"
)
plt.title("Normal vs Abnormal Consumption")
plt.xlabel("Anomaly Label (0=Normal, 1=Abnormal)")
plt.ylabel("Consumption (kWh)")
plt.tight_layout()
plt.savefig(output_dir / "anomaly_comparison.png")
plt.show()

# 5. Household consumption comparison
household_avg = synthetic.groupby(
    "household_id"
)["consumption_kwh"].mean().sort_values()

plt.figure(figsize=(12, 6))
household_avg.plot(kind="bar")
plt.title("Average Electricity Consumption by Household")
plt.xlabel("Household")
plt.ylabel("Average Consumption (kWh)")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig(output_dir / "household_comparison.png")
plt.show()

print("EDA completed successfully!")
print("\nAverage consumption by hour:")
print(hourly_avg)

print("\nEDA plots saved in:", output_dir)
