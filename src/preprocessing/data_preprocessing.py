import pandas as pd

# Load dataset
df = pd.read_csv("data/raw/telco/WA_Fn-UseC_-Telco-Customer-Churn.csv")

print("Shape:", df.shape)
print("\nColumns:")
print(df.columns.tolist())


print(df.info())

print(df.describe())

print(df.head())


print(df.isnull().sum())


print("Duplicate Rows:", df.duplicated().sum())


print(df["Churn Label"].value_counts())

df.to_csv(
    "data/processed/telco_clean.csv",
    index=False
)