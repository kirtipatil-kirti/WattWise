
import pandas as pd
import numpy as np
import joblib

from pathlib import Path

from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor

from sklearn.metrics import mean_absolute_error
from sklearn.metrics import mean_squared_error, r2_score


# 1. Project paths
BASE_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BASE_DIR / "data" / "processed" / "hourly_consumption.csv"

MODEL_DIR = BASE_DIR / "ml" / "saved_models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# 2. Load dataset
df = pd.read_csv(DATA_PATH)

df["timestamp"] = pd.to_datetime(df["timestamp"])

df = df.sort_values(
    ["household_id", "timestamp"]
).reset_index(drop=True)

print("Dataset loaded successfully!")
print("Original shape:", df.shape)


# 3. Feature engineering

df["hour"] = df["timestamp"].dt.hour
df["day"] = df["timestamp"].dt.day
df["month"] = df["timestamp"].dt.month
df["day_of_week"] = df["timestamp"].dt.dayofweek

# Previous consumption readings
df["lag_1"] = df.groupby(
    "household_id"
)["consumption_kwh"].shift(1)

df["lag_24"] = df.groupby(
    "household_id"
)["consumption_kwh"].shift(24)

# Target: next recorded consumption
df["target"] = df.groupby(
    "household_id"
)["consumption_kwh"].shift(-1)


# 4. Remove rows with missing lag/target values
df = df.dropna().reset_index(drop=True)

features = [
    "hour",
    "day",
    "month",
    "day_of_week",
    "lag_1",
    "lag_24"
]

X = df[features]
y = df["target"]

print("\nFeatures:", features)
print("Final dataset shape:", df.shape)


# 5. Chronological train-test split
# First 80% for training, last 20% for testing

cutoff = df["timestamp"].quantile(0.80)

train_mask = df["timestamp"] <= cutoff

X_train = X.loc[train_mask]
X_test = X.loc[~train_mask]

y_train = y.loc[train_mask]
y_test = y.loc[~train_mask]

print("\nTraining records:", len(X_train))
print("Testing records:", len(X_test))


# 6. Initialize models
models = {
    "Linear Regression": LinearRegression(),

    "Decision Tree": DecisionTreeRegressor(
        max_depth=10,
        random_state=42
    ),

    "Random Forest": RandomForestRegressor(
        n_estimators=100,
        max_depth=15,
        random_state=42,
        n_jobs=-1
    )
}


# 7. Train and evaluate models
results = []

trained_models = {}

for name, model in models.items():

    print(f"\nTraining {name}...")

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    mae = mean_absolute_error(
        y_test, predictions
    )

    rmse = np.sqrt(
        mean_squared_error(y_test, predictions)
    )

    r2 = r2_score(y_test, predictions)

    results.append({
        "Model": name,
        "MAE": mae,
        "RMSE": rmse,
        "R2 Score": r2
    })

    trained_models[name] = model

    print("MAE:", round(mae, 4))
    print("RMSE:", round(rmse, 4))
    print("R2 Score:", round(r2, 4))


# 8. Compare models
results_df = pd.DataFrame(results)

results_df = results_df.sort_values(
    by="RMSE"
)

print("\n===== MODEL COMPARISON =====")
print(results_df.to_string(index=False))


# 9. Save all trained models
for name, model in trained_models.items():

    filename = name.lower().replace(" ", "_") + ".pkl"

    joblib.dump(
        {
            "model": model,
            "features": features
        },
        MODEL_DIR / filename
    )


# 10. Save evaluation report
results_df.to_csv(
    REPORT_DIR / "regression_results.csv",
    index=False
)

best_model_name = results_df.iloc[0]["Model"]

print("\nBest model:", best_model_name)

print("\nAll regression models saved successfully!")
print("Evaluation report saved successfully!")
