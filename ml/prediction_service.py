
import joblib
import pandas as pd
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parents[1]
MODEL_DIR = BASE_DIR / "ml" / "saved_models"

# Load trained models
regression_artifact = joblib.load(
    MODEL_DIR / "random_forest.pkl"
)
regression_model = regression_artifact["model"]
regression_features = regression_artifact["features"]

classification_model = joblib.load(
    MODEL_DIR / "best_classification_model.pkl"
)

clustering_artifact = joblib.load(
    MODEL_DIR / "kmeans_clustering_model.pkl"
)
clustering_model = clustering_artifact["pipeline"]
clustering_features = clustering_artifact["features"]
cluster_names = clustering_artifact["cluster_names"]


# 1. Consumption prediction
def predict_consumption(
    hour, day, month, day_of_week, lag_1, lag_24
):
    input_data = pd.DataFrame([{
        "hour": hour,
        "day": day,
        "month": month,
        "day_of_week": day_of_week,
        "lag_1": lag_1,
        "lag_24": lag_24
    }])

    input_data = input_data[regression_features]
    prediction = regression_model.predict(input_data)[0]

    return {
        "predicted_consumption_kwh": round(float(prediction), 3)
    }


# 2. Anomaly detection
def detect_anomaly(consumption_kwh, timestamp, household_id):
    timestamp = pd.to_datetime(timestamp)

    input_data = pd.DataFrame([{
        "consumption_kwh": consumption_kwh,
        "hour": timestamp.hour,
        "day": timestamp.day,
        "month": timestamp.month,
        "day_of_week": timestamp.dayofweek,
        "household_id": str(household_id)
    }])

    prediction = classification_model.predict(input_data)[0]
    probabilities = classification_model.predict_proba(input_data)[0]
    classes = list(classification_model.classes_)

    abnormal_probability = (
        float(probabilities[classes.index(1)])
        if 1 in classes else 0.0
    )

    return {
        "anomaly_detected": bool(prediction == 1),
        "abnormal_probability": round(abnormal_probability, 4)
    }


# 3. Household classification
def classify_household(
    avg_consumption,
    max_consumption,
    min_consumption,
    std_consumption,
    night_consumption,
    day_consumption
):
    input_data = pd.DataFrame([{
        "avg_consumption": avg_consumption,
        "max_consumption": max_consumption,
        "min_consumption": min_consumption,
        "std_consumption": std_consumption,
        "night_consumption": night_consumption,
        "day_consumption": day_consumption
    }])

    input_data = input_data[clustering_features]
    cluster = clustering_model.predict(input_data)[0]

    return {
        "cluster": int(cluster),
        "usage_category": cluster_names[int(cluster)]
    }
