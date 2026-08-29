import os
import joblib
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report


# ==================================================
# 1. PATHS
# ==================================================

DATA_PATH = (
    "data/raw/telco/"
    "WA_Fn-UseC_-Telco-Customer-Churn.csv"
)

MODEL_DIR = "models"

os.makedirs(MODEL_DIR, exist_ok=True)


# ==================================================
# 2. LOAD DATA
# ==================================================

print("\nLoading Telco Customer Churn dataset...")

df = pd.read_csv(DATA_PATH)

print("Dataset Shape:", df.shape)


# ==================================================
# 3. CHECK REQUIRED COLUMNS
# ==================================================

required_columns = [
    "Tenure Months",
    "Monthly Charges",
    "Total Charges",
    "Churn Value"
]

print("\nChecking required columns...")

for column in required_columns:

    if column not in df.columns:

        raise ValueError(
            f"Required column not found: {column}"
        )

print("All required columns found.")


# ==================================================
# 4. CLEAN DATA
# ==================================================

df["Total Charges"] = pd.to_numeric(
    df["Total Charges"],
    errors="coerce"
)

df["Total Charges"] = df[
    "Total Charges"
].fillna(
    df["Total Charges"].median()
)


# ==================================================
# 5. FEATURES AND TARGET
# ==================================================

features = [
    "Tenure Months",
    "Monthly Charges",
    "Total Charges"
]

target = "Churn Value"

X = df[features].copy()

y = df[target].copy()


# ==================================================
# 6. REMOVE INVALID TARGET VALUES
# ==================================================

valid_rows = y.notna()

X = X[valid_rows]

y = y[valid_rows]


# ==================================================
# 7. TRAIN TEST SPLIT
# ==================================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)


print("\nTraining samples:", len(X_train))

print("Testing samples:", len(X_test))


# ==================================================
# 8. FEATURE SCALING
# ==================================================

scaler = StandardScaler()

X_train_scaled = scaler.fit_transform(
    X_train
)

X_test_scaled = scaler.transform(
    X_test
)


# ==================================================
# 9. RANDOM FOREST MODEL
# ==================================================

print("\nTraining Random Forest model...")

model = RandomForestClassifier(
    n_estimators=200,
    random_state=42,
    class_weight="balanced"
)

model.fit(
    X_train_scaled,
    y_train
)


# ==================================================
# 10. PREDICTION
# ==================================================

y_pred = model.predict(
    X_test_scaled
)


# ==================================================
# 11. EVALUATION
# ==================================================

accuracy = accuracy_score(
    y_test,
    y_pred
)

print("\n======================================")
print("MODEL EVALUATION")
print("======================================")

print(
    f"Accuracy: {accuracy:.4f}"
)

print("\nClassification Report:")

print(
    classification_report(
        y_test,
        y_pred
    )
)


# ==================================================
# 12. SAVE MODEL
# ==================================================

joblib.dump(
    model,
    "models/churn_prediction.pkl"
)


# ==================================================
# 13. SAVE SCALER
# ==================================================

joblib.dump(
    scaler,
    "models/scaler.pkl"
)


# ==================================================
# 14. SAVE FEATURE COLUMNS
# ==================================================

joblib.dump(
    features,
    "models/churn_features.pkl"
)


# ==================================================
# 15. FEATURE IMPORTANCE
# ==================================================

importance = pd.DataFrame({
    "Feature": features,
    "Importance": model.feature_importances_
})

importance = importance.sort_values(
    by="Importance",
    ascending=False
)

importance.to_csv(
    "models/churn_feature_importance.csv",
    index=False
)


# ==================================================
# 16. SUCCESS
# ==================================================

print("\n======================================")
print("SUCCESS!")
print("======================================")

print(
    "Saved: models/churn_prediction.pkl"
)

print(
    "Saved: models/scaler.pkl"
)

print(
    "Saved: models/churn_features.pkl"
)

print(
    "Saved: models/churn_feature_importance.csv"
)

print(
    "\nChurn model training completed successfully."
)