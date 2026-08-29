import joblib
import pandas as pd


MODEL_PATH = "models/churn_prediction_pipeline.pkl"


# Load trained pipeline
model = joblib.load(MODEL_PATH)


def predict_churn(customer_data):
    """
    Predict customer churn using the trained
    preprocessing + Random Forest pipeline.
    """

    # Convert dictionary to DataFrame
    input_df = pd.DataFrame([customer_data])

    # Prediction
    prediction = model.predict(input_df)[0]

    # Churn probability
    probability = model.predict_proba(input_df)[0][1]

    return int(prediction), float(probability)