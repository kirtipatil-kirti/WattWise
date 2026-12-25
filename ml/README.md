# WattWise — Machine Learning Module (Member 4)

This module implements energy consumption forecasting, anomaly detection, and household usage clustering for **WattWise – AI-Powered Energy Consumption Intelligence**.

## 1. Dataset & ETL Input
- **Raw dataset:** `data/raw/synthetic_indian_households.csv` (prepared by Member 5; gitignored)
- **Processed dataset:** `data/processed/hourly_consumption.csv` (prepared by Member 5; gitignored)
- **Households:** 20 households
- **Classification class distribution:**
  - Normal (`0`): 86,061 records
  - Abnormal (`1`): 339 records

> **Note:** Raw and processed CSV files are excluded by `.gitignore`. Place Member 5's ETL outputs in `data/raw/` and `data/processed/` before retraining.

## 2. Feature Engineering
- **Regression features:** `hour`, `day`, `month`, `day_of_week`, `lag_1`, `lag_24`
- **Classification features:** `consumption_kwh`, `hour`, `day`, `month`, `day_of_week`, `household_id` (stored as string)
- **Clustering features (per household):** `avg_consumption`, `max_consumption`, `min_consumption`, `std_consumption`, `night_consumption`, `day_consumption`

## 3. Models & Evaluation Results

### A. Regression (Consumption Forecasting)
Models trained: Linear Regression, Decision Tree Regressor, Random Forest Regressor.
- **Best model:** Random Forest Regressor (selected by lowest RMSE)
- **MAE:** `0.4062`
- **RMSE:** `0.5671`
- **R²:** `0.4228`
- Results file: `reports/regression_results.csv`

### B. Classification (Anomaly Detection)
Models trained: Logistic Regression, Decision Tree Classifier, Random Forest Classifier.
- **Best model:** Random Forest Classifier
- **Accuracy:** `0.9981`
- **Precision:** `0.9730`
- **Recall:** `0.5294`
- **F1 Score:** `0.6857`
- **PR-AUC:** `0.7043`
- Results file: `reports/classification_results.csv`
- Confusion matrix: `ml/eda_plots/classification_confusion_matrix.png`

> **Imbalance Note:** The dataset is highly imbalanced (86,061 normal vs. 339 abnormal). Accuracy alone should **not** be used to evaluate anomaly detection performance; rely on Precision, Recall, F1 Score, and PR-AUC.

### C. Clustering (Household Profiling)
Algorithm: K-Means (`k=3`)
- **Silhouette Score:** `0.416`
- **Distribution (20 households):**
  - Low Consumption: 6
  - Moderate Consumption: 12
  - High Consumption: 2
- Results files: `reports/household_clusters.csv`, `reports/clustering_results.json`
- Plot: `ml/eda_plots/kmeans_clusters.png`

## 4. Saved Model Files (`ml/saved_models/`)
| File | Description |
| :--- | :--- |
| `random_forest.pkl` | Best regression artifact (`model`, `features`) |
| `decision_tree.pkl` | Decision Tree regressor |
| `linear_regression.pkl` | Linear Regression model |
| `best_classification_model.pkl` | Best anomaly detection pipeline |
| `kmeans_clustering_model.pkl` | K-Means artifact (`pipeline`, `features`, `cluster_names`) |

## 5. Folder Contents
- `eda.py` — Generates exploratory plots in `ml/eda_plots/`
- `preprocessing.py` — Feature engineering helpers
- `regression.py` — Trains and saves regression models
- `classification.py` — Trains and saves classification models
- `clustering.py` — Runs K-Means clustering and saves artifacts
- `evaluation.py` — Compares all models and writes `reports/final_ml_evaluation.json`
- `prediction_service.py` — Loads trained models and exposes inference functions
- `test_prediction_service.py` — Verifies all three prediction functions

## 6. Setup & How to Run
Install dependencies (Python 3.11):
```powershell
pip install -r ml/requirements.txt