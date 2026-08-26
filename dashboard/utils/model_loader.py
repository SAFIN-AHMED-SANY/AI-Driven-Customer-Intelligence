import joblib


def load_churn_model():
    return joblib.load(
        "models/churn_prediction.pkl"
    )


def load_segmentation_model():
    return joblib.load(
        "models/customer_segmentation.pkl"
    )


def load_recommendation_model():
    return joblib.load(
        "models/product_similarity.pkl"
    )


def load_customer_product_matrix():
    return joblib.load(
        "models/customer_product_matrix.pkl"
    )

