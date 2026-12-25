
from prediction_service import (
    predict_consumption,
    detect_anomaly,
    classify_household
)

print("\n1. Consumption Prediction:")
print(predict_consumption(
    hour=18,
    day=15,
    month=12,
    day_of_week=1,
    lag_1=1.5,
    lag_24=1.8
))

print("\n2. Anomaly Detection:")
print(detect_anomaly(
    consumption_kwh=5.5,
    timestamp="2026-12-15 18:00:00",
    household_id="IN_HOME_001"
))

print("\n3. Household Classification:")
print(classify_household(
    avg_consumption=0.60,
    max_consumption=5.5,
    min_consumption=0.04,
    std_consumption=0.44,
    night_consumption=0.38,
    day_consumption=0.52
))
