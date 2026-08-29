import os
import joblib
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)


# ============================================================
# 1. PATHS
# ============================================================

DATA_PATH = (
    "data/raw/telco/"
    "WA_Fn-UseC_-Telco-Customer-Churn.csv"
)

MODEL_DIR = "models"

os.makedirs(
    MODEL_DIR,
    exist_ok=True
)


# ============================================================
# 2. LOAD DATA
# ============================================================

print("Loading dataset...")

df = pd.read_csv(DATA_PATH)

print(
    "Dataset shape:",
    df.shape
)


# ============================================================
# 3. CLEAN COLUMN NAMES
# ============================================================

df.columns = (
    df.columns
    .str.strip()
)

print("\nColumns found:")

for col in df.columns:
    print("-", col)


# ============================================================
# 4. TARGET COLUMN
# ============================================================

TARGET = "Churn Label"

if TARGET not in df.columns:

    raise ValueError(
        f"Target column '{TARGET}' was not found."
    )


# Convert target to 0/1

df[TARGET] = (
    df[TARGET]
    .astype(str)
    .str.strip()
    .map({
        "Yes": 1,
        "No": 0
    })
)


# Remove rows with missing target

df = df.dropna(
    subset=[TARGET]
)


# ============================================================
# 5. REMOVE DATA LEAKAGE
# ============================================================

columns_to_remove = [
    "CustomerID",
    "Count",
    "Churn Value",
    "Churn Score",
    "Churn Reason",
    "CLTV"
]


columns_to_remove = [
    col
    for col in columns_to_remove
    if col in df.columns
]


print("\nRemoved columns:")

for col in columns_to_remove:
    print("-", col)


# ============================================================
# 6. FEATURES AND TARGET
# ============================================================

X = df.drop(
    columns=[TARGET] + columns_to_remove
)

y = df[TARGET]


# ============================================================
# 7. FIX NUMERIC COLUMNS
# ============================================================

# Your dataset uses "Total Charges"
# NOT "TotalCharges"

if "Total Charges" in X.columns:

    X["Total Charges"] = pd.to_numeric(
        X["Total Charges"],
        errors="coerce"
    )


if "Monthly Charges" in X.columns:

    X["Monthly Charges"] = pd.to_numeric(
        X["Monthly Charges"],
        errors="coerce"
    )


if "Tenure Months" in X.columns:

    X["Tenure Months"] = pd.to_numeric(
        X["Tenure Months"],
        errors="coerce"
    )


# ============================================================
# 8. IDENTIFY FEATURE TYPES
# ============================================================

numeric_features = X.select_dtypes(
    include=["int64", "float64"]
).columns.tolist()


categorical_features = X.select_dtypes(
    include=["object", "bool"]
).columns.tolist()


print(
    "\nNumeric features:"
)

for col in numeric_features:
    print("-", col)


print(
    "\nCategorical features:"
)

for col in categorical_features:
    print("-", col)


# ============================================================
# 9. NUMERIC PREPROCESSING
# ============================================================

numeric_pipeline = Pipeline(
    steps=[
        (
            "imputer",
            SimpleImputer(
                strategy="median"
            )
        )
    ]
)


# ============================================================
# 10. CATEGORICAL PREPROCESSING
# ============================================================

categorical_pipeline = Pipeline(
    steps=[
        (
            "imputer",
            SimpleImputer(
                strategy="most_frequent"
            )
        ),

        (
            "encoder",
            OneHotEncoder(
                handle_unknown="ignore"
            )
        )
    ]
)


# ============================================================
# 11. COLUMN TRANSFORMER
# ============================================================

preprocessor = ColumnTransformer(
    transformers=[

        (
            "numeric",
            numeric_pipeline,
            numeric_features
        ),

        (
            "categorical",
            categorical_pipeline,
            categorical_features
        )
    ]
)


# ============================================================
# 12. RANDOM FOREST
# ============================================================

classifier = RandomForestClassifier(
    n_estimators=300,
    random_state=42,
    class_weight="balanced",
    n_jobs=-1
)


# ============================================================
# 13. COMPLETE ML PIPELINE
# ============================================================

pipeline = Pipeline(
    steps=[

        (
            "preprocessor",
            preprocessor
        ),

        (
            "classifier",
            classifier
        )
    ]
)


# ============================================================
# 14. TRAIN / TEST SPLIT
# ============================================================

X_train, X_test, y_train, y_test = train_test_split(

    X,
    y,

    test_size=0.20,

    random_state=42,

    stratify=y
)


print(
    "\nTraining Random Forest model..."
)


# ============================================================
# 15. TRAIN MODEL
# ============================================================

pipeline.fit(
    X_train,
    y_train
)


# ============================================================
# 16. PREDICTION
# ============================================================

y_pred = pipeline.predict(
    X_test
)


# ============================================================
# 17. MODEL EVALUATION
# ============================================================

accuracy = accuracy_score(
    y_test,
    y_pred
)


print(
    "\n"
    + "=" * 60
)

print(
    "MODEL PERFORMANCE"
)

print(
    "=" * 60
)

print(
    f"Accuracy: {accuracy:.4f}"
)


print(
    "\nClassification Report:"
)

print(
    classification_report(
        y_test,
        y_pred
    )
)


print(
    "\nConfusion Matrix:"
)

print(
    confusion_matrix(
        y_test,
        y_pred
    )
)


# ============================================================
# 18. SAVE MODEL
# ============================================================

model_path = (
    "models/churn_prediction_pipeline.pkl"
)

joblib.dump(
    pipeline,
    model_path
)


# ============================================================
# 19. SAVE MODEL INFORMATION
# ============================================================

model_info = {

    "target": TARGET,

    "numeric_features":
        numeric_features,

    "categorical_features":
        categorical_features,

    "removed_columns":
        columns_to_remove,

    "accuracy":
        accuracy
}


joblib.dump(
    model_info,
    "models/churn_model_info.pkl"
)


# ============================================================
# 20. FINAL MESSAGE
# ============================================================

print(
    "\n"
    + "=" * 60
)

print(
    "MODEL TRAINING COMPLETED SUCCESSFULLY!"
)

print(
    "=" * 60
)

print(
    "\nSaved files:"
)

print(
    "1. models/churn_prediction_pipeline.pkl"
)

print(
    "2. models/churn_model_info.pkl"
)