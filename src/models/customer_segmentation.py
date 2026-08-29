import os
import pandas as pd
import joblib

from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score


# ==================================================
# 1. PATHS
# ==================================================

DATA_PATH = "data/processed/telco_clean.csv"

MODEL_PATH = "models/customer_segmentation.pkl"

OUTPUT_PATH = "data/processed/customer_segmented.csv"


os.makedirs("models", exist_ok=True)
os.makedirs("data/processed", exist_ok=True)


# ==================================================
# 2. LOAD DATA
# ==================================================

print("\nLoading customer data...")

df = pd.read_csv(DATA_PATH)

print("Dataset Shape:", df.shape)


# ==================================================
# 3. CHECK AVAILABLE COLUMNS
# ==================================================

print("\nAvailable columns:")

for column in df.columns:
    print("-", column)


# ==================================================
# 4. FIND CORRECT COLUMN NAMES
# ==================================================

def find_column(possible_names):

    for name in possible_names:

        if name in df.columns:
            return name

    raise ValueError(
        "None of these columns were found: "
        + str(possible_names)
    )


tenure_col = find_column([
    "tenure",
    "Tenure Months",
    "TenureMonths"
])


monthly_col = find_column([
    "MonthlyCharges",
    "Monthly Charges",
    "Monthly_Charges"
])


total_col = find_column([
    "TotalCharges",
    "Total Charges",
    "Total_Charges"
])


print("\nDetected columns:")

print("Tenure:", tenure_col)

print("Monthly Charges:", monthly_col)

print("Total Charges:", total_col)


# ==================================================
# 5. CREATE STANDARDIZED COLUMNS
# ==================================================

df["tenure"] = pd.to_numeric(
    df[tenure_col],
    errors="coerce"
)

df["MonthlyCharges"] = pd.to_numeric(
    df[monthly_col],
    errors="coerce"
)

df["TotalCharges"] = pd.to_numeric(
    df[total_col],
    errors="coerce"
)


# ==================================================
# 6. HANDLE MISSING VALUES
# ==================================================

df["tenure"] = df["tenure"].fillna(
    df["tenure"].median()
)

df["MonthlyCharges"] = df["MonthlyCharges"].fillna(
    df["MonthlyCharges"].median()
)

df["TotalCharges"] = df["TotalCharges"].fillna(
    df["TotalCharges"].median()
)


# ==================================================
# 7. SELECT FEATURES
# ==================================================

features = [
    "tenure",
    "MonthlyCharges",
    "TotalCharges"
]

X = df[features].copy()


print("\nClustering features:")

print(features)


# ==================================================
# 8. SCALE FEATURES
# ==================================================

print("\nScaling features...")

scaler = StandardScaler()

X_scaled = scaler.fit_transform(X)


# ==================================================
# 9. TEST DIFFERENT K VALUES
# ==================================================

print("\n==========================================")
print("CLUSTER EVALUATION")
print("==========================================")

scores = {}

for k in range(2, 7):

    model = KMeans(
        n_clusters=k,
        random_state=42,
        n_init=10
    )

    labels = model.fit_predict(
        X_scaled
    )

    score = silhouette_score(
        X_scaled,
        labels
    )

    scores[k] = score

    print(
        f"K={k} | "
        f"Silhouette Score={score:.4f}"
    )


# ==================================================
# 10. FINAL K-MEANS
# ==================================================

n_clusters = 4

print(
    f"\nTraining final K-Means model "
    f"with {n_clusters} clusters..."
)


kmeans = KMeans(
    n_clusters=n_clusters,
    random_state=42,
    n_init=10
)


df["Cluster"] = kmeans.fit_predict(
    X_scaled
)


# ==================================================
# 11. FINAL SILHOUETTE SCORE
# ==================================================

final_score = silhouette_score(
    X_scaled,
    df["Cluster"]
)


print(
    f"Final Silhouette Score: "
    f"{final_score:.4f}"
)


# ==================================================
# 12. CLUSTER SUMMARY
# ==================================================

cluster_summary = df.groupby(
    "Cluster"
)[
    [
        "tenure",
        "MonthlyCharges",
        "TotalCharges"
    ]
].mean()


cluster_summary["Score"] = (

    cluster_summary["MonthlyCharges"] * 0.30

    +

    cluster_summary["TotalCharges"] * 0.50

    +

    cluster_summary["tenure"] * 0.20
)


# ==================================================
# 13. ASSIGN BUSINESS SEGMENTS
# ==================================================

sorted_clusters = (
    cluster_summary["Score"]
    .sort_values(
        ascending=False
    )
    .index
    .tolist()
)


segment_names = [
    "Premium",
    "Loyal",
    "Regular",
    "At Risk"
]


cluster_to_segment = {}


for cluster, segment in zip(
    sorted_clusters,
    segment_names
):

    cluster_to_segment[
        cluster
    ] = segment


df["CustomerSegment"] = (
    df["Cluster"]
    .map(cluster_to_segment)
)


# ==================================================
# 14. SEGMENT SUMMARY
# ==================================================

summary = df.groupby(
    "CustomerSegment"
).agg(

    Customers=(
        "CustomerSegment",
        "count"
    ),

    AvgTenure=(
        "tenure",
        "mean"
    ),

    AvgMonthlyCharges=(
        "MonthlyCharges",
        "mean"
    ),

    AvgTotalCharges=(
        "TotalCharges",
        "mean"
    )

).reset_index()


print("\n==========================================")
print("CUSTOMER SEGMENTATION SUMMARY")
print("==========================================")

print(
    summary.round(2)
)


# ==================================================
# 15. CHURN ANALYSIS
# ==================================================

churn_column = None

for possible in [
    "Churn Value",
    "ChurnValue",
    "Churn"
]:

    if possible in df.columns:

        churn_column = possible
        break


if churn_column is not None:

    df[churn_column] = pd.to_numeric(
        df[churn_column],
        errors="coerce"
    )

    churn_summary = df.groupby(
        "CustomerSegment"
    )[churn_column].mean() * 100

    print(
        "\n=========================================="
    )

    print(
        "CHURN RATE BY SEGMENT"
    )

    print(
        "=========================================="
    )

    print(
        churn_summary.round(2)
    )


# ==================================================
# 16. SAVE MODEL
# ==================================================

joblib.dump(

    {
        "model": kmeans,

        "scaler": scaler,

        "features": features,

        "cluster_mapping": cluster_to_segment,

        "silhouette_score": final_score

    },

    MODEL_PATH
)


# ==================================================
# 17. SAVE SEGMENTED DATA
# ==================================================

df.to_csv(

    OUTPUT_PATH,

    index=False
)


# ==================================================
# 18. FINAL SUMMARY
# ==================================================

print("\n==========================================")
print("SEGMENTATION COMPLETED SUCCESSFULLY")
print("==========================================")

print(
    f"Model saved: {MODEL_PATH}"
)

print(
    f"Data saved: {OUTPUT_PATH}"
)

print(
    f"Silhouette Score: {final_score:.4f}"
)

print(
    "\nCustomer distribution:"
)

print(
    df["CustomerSegment"]
    .value_counts()
)


print(
    "\nNext step: Run clv_analysis.py"
)