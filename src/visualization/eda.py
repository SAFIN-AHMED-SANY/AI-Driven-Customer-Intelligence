import pandas as pd
import matplotlib.pyplot as plt
import plotly.express as px

df = pd.read_csv("data/processed/telco_clean.csv")

df = pd.read_csv("data/processed/telco_clean.csv")

print(df["Churn"].value_counts())

fig = px.histogram(
    df,
    x="Churn",
    color="Churn",
    title="Customer Churn Distribution"
)

fig.show()

fig = px.histogram(
    df,
    x="gender",
    color="gender",
    title="Customer Gender Distribution"
)

fig.show()

fig = px.histogram(
    df,
    x="SeniorCitizen",
    color="SeniorCitizen",
    title="Senior Citizen Distribution"
)

fig.show()

fig = px.box(
    df,
    y="MonthlyCharges",
    color="Churn",
    title="Monthly Charges vs Churn"
)

fig.show()

fig = px.histogram(
    df,
    x="PaymentMethod",
    color="Churn",
    title="Payment Method Analysis"
)

fig.show()

fig = px.histogram(
    df,
    x="Contract",
    color="Churn",
    title="Contract Type Analysis"
)

fig.show()

fig = px.histogram(
    df,
    x="Contract",
    color="Churn",
    title="Contract Type Analysis"
)

fig.show()

fig = px.histogram(
    df,
    x="tenure",
    color="Churn",
    nbins=30,
    title="Customer Tenure Analysis"
)

fig.show()

numeric_df = df.select_dtypes(include=["number"])
corr = numeric_df.corr()

print(corr)

print(df.describe())