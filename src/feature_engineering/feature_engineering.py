import pandas as pd
from sklearn.preprocessing import LabelEncoder
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import joblib

df = pd.read_csv("data/processed/telco_clean.csv")

print(df.dtypes)

print(df.dtypes)

df["TotalCharges"] = pd.to_numeric(
    df["TotalCharges"],
    errors="coerce"
)

df["TotalCharges"].fillna(
    df["TotalCharges"].median(),
    inplace=True
)

df.drop("customerID", axis=1, inplace=True)

df["Churn"] = df["Churn"].map({
    "No":0,
    "Yes":1
})

df = pd.get_dummies(
    df,
    drop_first=True
)

X = df.drop("Churn", axis=1)

y = df["Churn"]

X_train, X_test, y_train, y_test = train_test_split(

    X,
    y,

    test_size=0.20,

    random_state=42,

    stratify=y

)

scaler = StandardScaler()

X_train = scaler.fit_transform(X_train)

X_test = scaler.transform(X_test)

joblib.dump(
    scaler,
    "models/scaler.pkl"
)

joblib.dump(
    X_train,
    "models/X_train.pkl"
)

joblib.dump(
    X_test,
    "models/X_test.pkl"
)

joblib.dump(
    y_train,
    "models/y_train.pkl"
)

joblib.dump(
    y_test,
    "models/y_test.pkl"
)

print(X_train.shape)

print(X_test.shape)

print(y_train.shape)

print(y_test.shape)

