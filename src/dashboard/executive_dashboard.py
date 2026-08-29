import pandas as pd


DATA_PATH = (
    "data/raw/telco/"
    "WA_Fn-UseC_-Telco-Customer-Churn.csv"
)


def load_customer_data():

    df = pd.read_csv(DATA_PATH)

    # Convert Total Charges
    df["Total Charges"] = pd.to_numeric(
        df["Total Charges"],
        errors="coerce"
    )

    df["Total Charges"] = df[
        "Total Charges"
    ].fillna(0)

    return df


def get_dashboard_metrics(df):

    total_customers = len(df)

    churned_customers = (
        df["Churn Value"] == 1
    ).sum()

    churn_rate = (
        churned_customers /
        total_customers
    ) * 100

    avg_monthly_charges = (
        df["Monthly Charges"].mean()
    )

    avg_tenure = (
        df["Tenure Months"].mean()
    )

    total_revenue = (
        df["Total Charges"].sum()
    )

    metrics = {

        "total_customers":
            total_customers,

        "churned_customers":
            churned_customers,

        "churn_rate":
            churn_rate,

        "avg_monthly_charges":
            avg_monthly_charges,

        "avg_tenure":
            avg_tenure,

        "total_revenue":
            total_revenue
    }

    return metrics