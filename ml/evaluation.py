
import pandas as pd
import matplotlib.pyplot as plt
import json

from pathlib import Path


# 1. Project paths
BASE_DIR = Path(__file__).resolve().parents[1]

REPORT_DIR = BASE_DIR / "reports"
PLOT_DIR = BASE_DIR / "ml" / "eda_plots"

PLOT_DIR.mkdir(parents=True, exist_ok=True)


# 2. Load regression results
regression_path = REPORT_DIR / "regression_results.csv"

regression = pd.read_csv(regression_path)

print("\n===== REGRESSION EVALUATION =====")
print(regression.to_string(index=False))

# Best regression model: lowest RMSE
best_regression = regression.loc[
    regression["RMSE"].idxmin()
]

print("\nBest Regression Model:")
print(best_regression)


# 3. Load classification results
classification_path = REPORT_DIR / "classification_results.csv"

classification = pd.read_csv(classification_path)

print("\n===== CLASSIFICATION EVALUATION =====")
print(classification.to_string(index=False))

# Best classification model: highest F1 score
best_classification = classification.loc[
    classification["F1 Score"].idxmax()
]

print("\nBest Classification Model:")
print(best_classification)


# 4. Load clustering results
clustering_path = REPORT_DIR / "clustering_results.json"

with open(clustering_path, "r") as file:
    clustering = json.load(file)

print("\n===== CLUSTERING EVALUATION =====")
print("Algorithm:", clustering["algorithm"])
print("Number of clusters:", clustering["number_of_clusters"])
print("Silhouette Score:", clustering["silhouette_score"])
print("Number of households:", clustering["number_of_households"])
print("Cluster Distribution:", clustering["cluster_distribution"])


# 5. Regression comparison graph
plt.figure(figsize=(9, 5))

plt.bar(
    regression["Model"],
    regression["MAE"]
)

plt.title("Regression Model Comparison - MAE")
plt.xlabel("Model")
plt.ylabel("Mean Absolute Error (MAE)")
plt.xticks(rotation=15)
plt.tight_layout()

plt.savefig(
    PLOT_DIR / "regression_comparison.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()


# 6. Classification comparison graph
plt.figure(figsize=(9, 5))

plt.bar(
    classification["Model"],
    classification["F1 Score"]
)

plt.title("Classification Model Comparison - F1 Score")
plt.xlabel("Model")
plt.ylabel("F1 Score")
plt.xticks(rotation=15)
plt.tight_layout()

plt.savefig(
    PLOT_DIR / "classification_comparison.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()


# 7. Create consolidated evaluation summary
summary = {
    "project": "WattWise - AI Powered Energy Consumption Intelligence",

    "regression": {
        "best_model": str(best_regression["Model"]),
        "mae": float(best_regression["MAE"]),
        "rmse": float(best_regression["RMSE"]),
        "r2_score": float(best_regression["R2 Score"])
    },

    "classification": {
        "best_model": str(best_classification["Model"]),
        "accuracy": float(best_classification["Accuracy"]),
        "precision": float(best_classification["Precision"]),
        "recall": float(best_classification["Recall"]),
        "f1_score": float(best_classification["F1 Score"]),
        "pr_auc": float(best_classification["PR-AUC"])
    },

    "clustering": {
        "algorithm": clustering["algorithm"],
        "number_of_clusters": clustering["number_of_clusters"],
        "silhouette_score": clustering["silhouette_score"],
        "number_of_households": clustering["number_of_households"],
        "cluster_distribution": clustering["cluster_distribution"]
    }
}


# 8. Save consolidated report
summary_path = REPORT_DIR / "final_ml_evaluation.json"

with open(summary_path, "w") as file:
    json.dump(summary, file, indent=4)


# 9. Final output
print("\n====================================")
print("       WATTWISE ML EVALUATION       ")
print("====================================")

print("\nBest Regression Model:",
      summary["regression"]["best_model"])

print("Best Classification Model:",
      summary["classification"]["best_model"])

print("Clustering Silhouette Score:",
      summary["clustering"]["silhouette_score"])

print("\nAll evaluation results saved successfully!")
print("Final report:", summary_path)
print("Evaluation graphs saved in:", PLOT_DIR)
