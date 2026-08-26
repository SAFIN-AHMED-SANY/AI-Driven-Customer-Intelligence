import pandas as pd


def preprocess_telco_data(df):

    df = df.copy()

    if "customerID" in df.columns:
        df = df.drop(
            columns=["customerID"]
        )

    df["TotalCharges"] = pd.to_numeric(
        df["TotalCharges"],
        errors="coerce"
    )

    df["TotalCharges"] = df[
        "TotalCharges"
    ].fillna(
        df["TotalCharges"].median()
    )

    if "Churn" in df.columns:

        df["Churn"] = df[
            "Churn"
        ].map({
            "No": 0,
            "Yes": 1
        })

    df = pd.get_dummies(
        df,
        drop_first=True
    )

    return df


