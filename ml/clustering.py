
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
import json

from pathlib import Path

from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.decomposition import PCA
from sklearn.pipeline import Pipeline


# 1. Project paths
BASE_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = (
    BASE_DIR / "data" / "raw" /
    "synthetic_indian_households.csv"
)

MODEL_DIR = BASE_DIR / "ml" / "saved_models"
PLOT_DIR = BASE_DIR / "ml" / "eda_plots"
REPORT_DIR = BASE_DIR / "reports"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
PLOT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# 2. Load dataset
df = pd.read_csv(DATA_PATH)

df["timestamp"] = pd.to_datetime(df["timestamp"])

print("Dataset loaded successfully!")
print("Dataset shape:", df.shape)


# 3. Feature engineering
df["hour"] = df["timestamp"].dt.hour

df["is_night"] = (
    (df["hour"] >= 22) | (df["hour"] <= 5)
).astype(int)

df["is_day"] = (
    (df["hour"] >= 6) & (df["hour"] <= 17)
).astype(int)


# 4. Aggregate consumption by household
household_data = df.groupby("household_id").agg(
    avg_consumption=("consumption_kwh", "mean"),
    max_consumption=("consumption_kwh", "max"),
    min_consumption=("consumption_kwh", "min"),
    std_consumption=("consumption_kwh", "std"),
    night_consumption=("consumption_kwh",
                       lambda x: x[df.loc[x.index, "is_night"] == 1].mean()),
    day_consumption=("consumption_kwh",
                     lambda x: x[df.loc[x.index, "is_day"] == 1].mean())
).reset_index()

household_data = household_data.fillna(0)

print("\nHousehold feature data:")
print(household_data.head())

print("\nNumber of households:", len(household_data))


# 5. Select clustering features
features = [
    "avg_consumption",
    "max_consumption",
    "min_consumption",
    "std_consumption",
    "night_consumption",
    "day_consumption"
]

X = household_data[features]


# 6. Build K-Means pipeline
pipeline = Pipeline([
    ("scaler", StandardScaler()),
    ("kmeans", KMeans(
        n_clusters=3,
        random_state=42,
        n_init=10
    ))
])


# 7. Train model
print("\nTraining K-Means clustering model...")

clusters = pipeline.fit_predict(X)

household_data["cluster"] = clusters

print("Clustering completed!")


# 8. Evaluate clustering
scaled_data = pipeline.named_steps["scaler"].transform(X)

silhouette = silhouette_score(
    scaled_data,
    clusters
)

print("\nSilhouette Score:", round(silhouette, 4))


# 9. Cluster analysis
cluster_summary = household_data.groupby("cluster")[features].mean()

print("\n===== CLUSTER SUMMARY =====")
print(cluster_summary)


# 10. Assign descriptive cluster names
cluster_order = (
    cluster_summary["avg_consumption"]
    .sort_values()
    .index.tolist()
)

cluster_names = {
    cluster_order[0]: "Low Consumption",
    cluster_order[1]: "Moderate Consumption",
    cluster_order[2]: "High Consumption"
}

household_data["usage_category"] = (
    household_data["cluster"].map(cluster_names)
)

print("\n===== HOUSEHOLD GROUPS =====")
print(
    household_data[
        ["household_id", "cluster", "usage_category"]
    ].to_string(index=False)
)


# 11. Save trained model and cluster names
clustering_artifact = {
    "pipeline": pipeline,
    "features": features,
    "cluster_names": {
        int(k): v for k, v in cluster_names.items()
    }
}

joblib.dump(
    clustering_artifact,
    MODEL_DIR / "kmeans_clustering_model.pkl"
)

print("Clustering model and category mapping saved!")


# 12. Save household cluster assignments
household_data.to_csv(
    REPORT_DIR / "household_clusters.csv",
    index=False
)


# 13. Visualize clusters using PCA
pca = PCA(n_components=2)

pca_data = pca.fit_transform(scaled_data)

plt.figure(figsize=(10, 6))

sns.scatterplot(
    x=pca_data[:, 0],
    y=pca_data[:, 1],
    hue=household_data["usage_category"],
    palette="viridis",
    s=100
)

plt.title("Household Electricity Consumption Clusters")
plt.xlabel("Principal Component 1")
plt.ylabel("Principal Component 2")
plt.legend(title="Usage Category")

plt.tight_layout()

plt.savefig(
    PLOT_DIR / "kmeans_clusters.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()


# 14. Save cluster evaluation report
report = {
    "algorithm": "K-Means",
    "number_of_clusters": 3,
    "silhouette_score": float(silhouette),
    "number_of_households": int(len(household_data)),
    "cluster_distribution": {
        str(k): int(v)
        for k, v in household_data["usage_category"]
        .value_counts().items()
    }
}

with open(REPORT_DIR / "clustering_results.json", "w") as f:
    json.dump(report, f, indent=4)


print("\nClustering completed successfully!")
print("Model saved successfully!")
print("Cluster visualization saved successfully!")
print("Cluster report saved successfully!")
