import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
    roc_auc_score
)

df = pd.read_csv("data/processed/telco_clean.csv")

df["TotalCharges"] = pd.to_numeric(
    df["TotalCharges"],
    errors="coerce"
)

df["TotalCharges"] = df["TotalCharges"].fillna(
    df["TotalCharges"].median()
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

model = RandomForestClassifier(

    n_estimators=200,

    random_state=42

)

model.fit(
    X_train,
    y_train
)

prediction = model.predict(X_test)

probability = model.predict_proba(X_test)

print("Accuracy:", accuracy_score(y_test, prediction))

print("Precision:", precision_score(y_test, prediction))

print("Recall:", recall_score(y_test, prediction))

print("F1 Score:", f1_score(y_test, prediction))

print("ROC AUC:", roc_auc_score(y_test, probability[:,1]))


print(confusion_matrix(
    y_test,
    prediction
))

print(classification_report(
    y_test,
    prediction
))

joblib.dump(
    model,
    "models/churn_prediction.pkl"
)

joblib.dump(
    scaler,
    "models/scaler.pkl"
)

importance = pd.DataFrame({

    "Feature": X.columns,

    "Importance": model.feature_importances_

})

importance = importance.sort_values(
    by="Importance",
    ascending=False
)

print(importance.head(10))


feature_columns = X.columns.tolist()

joblib.dump(
    feature_columns,
    "models/churn_features.pkl"
)
