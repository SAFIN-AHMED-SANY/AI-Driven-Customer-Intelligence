import pandas as pd
import numpy as np
import plotly.express as px

df = pd.read_csv("data/processed/customer_segmented.csv")

df["TotalCharges"] = pd.to_numeric(
    df["TotalCharges"],
    errors="coerce"
)

df["TotalCharges"] = df["TotalCharges"].fillna(
    df["TotalCharges"].median()
)

df["CLV_Score"] = (

    df["MonthlyCharges"] * 0.30 +

    df["TotalCharges"] * 0.50 +

    df["tenure"] * 0.20

)


df = df.sort_values(

    by="CLV_Score",

    ascending=False

)

df["CustomerValue"] = pd.qcut(

    df["CLV_Score"],

    q=4,

    labels=[

        "Low Value",

        "Medium Value",

        "High Value",

        "VIP"

    ]

)

print(

    df["CustomerValue"].value_counts()

)

fig = px.histogram(

    df,

    x="CustomerValue",

    color="CustomerValue",

    title="Customer Lifetime Value Distribution"

)

fig.show()

print(

    df[

        [

            "customerID",

            "CLV_Score",

            "CustomerValue"

        ]

    ].head(10)

)


df.to_csv(

    "data/processed/customer_clv.csv",

    index=False

)

