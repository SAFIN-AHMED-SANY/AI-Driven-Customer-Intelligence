import joblib
import pandas as pd
import shap


MODEL_PATH = "models/churn_prediction.pkl"
SCALER_PATH = "models/scaler.pkl"


# --------------------------------------------------
# LOAD MODEL AND SCALER
# --------------------------------------------------

model = joblib.load(MODEL_PATH)
scaler = joblib.load(SCALER_PATH)


# --------------------------------------------------
# EXPLAIN CHURN
# --------------------------------------------------

def explain_churn(
    tenure_months,
    monthly_charges,
    total_charges,
    top_n=3
):

    # ----------------------------------------------
    # Create input dataframe
    # ----------------------------------------------

    input_df = pd.DataFrame({

        "Tenure Months": [
            tenure_months
        ],

        "Monthly Charges": [
            monthly_charges
        ],

        "Total Charges": [
            total_charges
        ]
    })

    # ----------------------------------------------
    # Scale input
    # ----------------------------------------------

    scaled_input = scaler.transform(
        input_df
    )

    # ----------------------------------------------
    # SHAP explainer
    # ----------------------------------------------

    explainer = shap.TreeExplainer(
        model
    )

    shap_values = explainer.shap_values(
        scaled_input
    )

    # ----------------------------------------------
    # Handle binary classification
    # ----------------------------------------------

    if isinstance(shap_values, list):

        values = shap_values[1][0]

    elif len(shap_values.shape) == 3:

        values = shap_values[0, :, 1]

    else:

        values = shap_values[0]

    # ----------------------------------------------
    # Feature names
    # ----------------------------------------------

    feature_names = [
        "Tenure Months",
        "Monthly Charges",
        "Total Charges"
    ]

    # ----------------------------------------------
    # Explanation dataframe
    # ----------------------------------------------

    explanation_df = pd.DataFrame({

        "Feature": feature_names,

        "SHAP Value": values

    })

    explanation_df["Impact"] = (
        explanation_df["SHAP Value"]
        .abs()
    )

    explanation_df["Direction"] = (
        explanation_df["SHAP Value"]
        .apply(
            lambda x:
            "Increases Churn"
            if x > 0
            else "Reduces Churn"
        )
    )

    # ----------------------------------------------
    # Sort by importance
    # ----------------------------------------------

    explanation_df = (
        explanation_df
        .sort_values(
            "Impact",
            ascending=False
        )
        .head(top_n)
        .reset_index(drop=True)
    )

    return explanation_df