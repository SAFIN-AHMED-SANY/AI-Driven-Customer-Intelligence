import pandas as pd
import joblib
import matplotlib.pyplot as plt

from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

df = pd.read_csv("data/processed/telco_clean.csv")

df["TotalCharges"] = pd.to_numeric(
    df["TotalCharges"],
    errors="coerce"
)

df["TotalCharges"] = df["TotalCharges"].fillna(
    df["TotalCharges"].median()
)

features = df[
    [
        "tenure",
        "MonthlyCharges",
        "TotalCharges"
    ]
]

df["TotalCharges"] = pd.to_numeric(
    df["TotalCharges"],
    errors="coerce"
)

df["TotalCharges"] = df["TotalCharges"].fillna(
    df["TotalCharges"].median()
)

features = df[
    [
        "tenure",
        "MonthlyCharges",
        "TotalCharges"
    ]
]

wcss = []

for i in range(2,11):

    model = KMeans(
        n_clusters=i,
        random_state=42,
        n_init=10
    )

    model.fit(features)

    wcss.append(model.inertia_)

plt.figure(figsize=(8,5))

plt.plot(range(2,11),wcss,marker="o")

plt.xlabel("Clusters")

plt.ylabel("WCSS")

plt.title("Elbow Method")

plt.show()

kmeans = KMeans(
    n_clusters=4,
    random_state=42,
    n_init=10
)

df["Cluster"] = kmeans.fit_predict(features)

score = silhouette_score(
    features,
    df["Cluster"]
)

print("Silhouette Score:", score)

summary = df.groupby("Cluster")[
    [
        "MonthlyCharges",
        "TotalCharges",
        "tenure"
    ]
].mean()

print(summary)


labels = {
    0:"Premium",
    1:"Loyal",
    2:"Regular",
    3:"At Risk"
}

df["CustomerSegment"] = df["Cluster"].map(labels)

joblib.dump(
    kmeans,
    "models/customer_segmentation.pkl"
)

df.to_csv(
    "data/processed/customer_segmented.csv",
    index=False
)

import plotly.express as px

fig = px.scatter(
    df,
    x="MonthlyCharges",
    y="TotalCharges",
    color="CustomerSegment",
    title="Customer Segmentation"
)

fig.show()