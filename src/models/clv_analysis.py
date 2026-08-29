import os
import pandas as pd
import numpy as np


# ==================================================
# 1. PATHS
# ==================================================

INPUT_PATH = (
    "data/processed/customer_segmented.csv"
)

OUTPUT_PATH = (
    "data/processed/customer_clv.csv"
)


os.makedirs(
    "data/processed",
    exist_ok=True
)


# ==================================================
# 2. LOAD DATA
# ==================================================

print("\nLoading segmented customer data...")

df = pd.read_csv(
    INPUT_PATH
)

print(
    "Dataset Shape:",
    df.shape
)


# ==================================================
# 3. CLEAN DATA
# ==================================================

df["TotalCharges"] = pd.to_numeric(
    df["TotalCharges"],
    errors="coerce"
)

df["MonthlyCharges"] = pd.to_numeric(
    df["MonthlyCharges"],
    errors="coerce"
)

df["tenure"] = pd.to_numeric(
    df["tenure"],
    errors="coerce"
)


df["TotalCharges"] = df["TotalCharges"].fillna(
    df["TotalCharges"].median()
)

df["MonthlyCharges"] = df["MonthlyCharges"].fillna(
    df["MonthlyCharges"].median()
)

df["tenure"] = df["tenure"].fillna(
    df["tenure"].median()
)


# ==================================================
# 4. CUSTOMER LIFETIME VALUE SCORE
# ==================================================

df["CLV_Score"] = (

    df["MonthlyCharges"] * 0.30

    +

    df["TotalCharges"] * 0.50

    +

    df["tenure"] * 0.20
)


# ==================================================
# 5. CUSTOMER VALUE CATEGORY
# ==================================================

df["CustomerValue"] = pd.qcut(

    df["CLV_Score"],

    q=4,

    labels=[
        "Low Value",
        "Medium Value",
        "High Value",
        "VIP"
    ],

    duplicates="drop"
)


# ==================================================
# 6. VALUE SUMMARY
# ==================================================

value_summary = df.groupby(
    "CustomerValue",
    observed=True
).agg(

    Customers=(
        "CustomerValue",
        "count"
    ),

    AvgCLV=(
        "CLV_Score",
        "mean"
    ),

    AvgMonthlyCharges=(
        "MonthlyCharges",
        "mean"
    ),

    AvgTenure=(
        "tenure",
        "mean"
    )
).reset_index()


print("\n==========================================")
print("CUSTOMER VALUE SUMMARY")
print("==========================================")

print(
    value_summary
)


# ==================================================
# 7. SEGMENT + VALUE ANALYSIS
# ==================================================

if "CustomerSegment" in df.columns:

    segment_value = pd.crosstab(

        df["CustomerSegment"],

        df["CustomerValue"],

        normalize="index"

    ) * 100

    print(
        "\n=========================================="
    )

    print(
        "SEGMENT VS CUSTOMER VALUE (%)"
    )

    print(
        "=========================================="
    )

    print(
        segment_value.round(2)
    )


# ==================================================
# 8. SORT BY CLV
# ==================================================

df = df.sort_values(

    by="CLV_Score",

    ascending=False
)


# ==================================================
# 9. SAVE
# ==================================================

df.to_csv(

    OUTPUT_PATH,

    index=False
)


# ==================================================
# 10. SUCCESS
# ==================================================

print("\n==========================================")
print("CLV ANALYSIS COMPLETED SUCCESSFULLY")
print("==========================================")

print(
    f"Saved: {OUTPUT_PATH}"
)

print(
    "\nTop 10 Customers by CLV:"
)

display_columns = [
    "CLV_Score",
    "CustomerValue"
]

if "customerID" in df.columns:

    display_columns.insert(
        0,
        "customerID"
    )

print(
    df[display_columns].head(10)
)