import joblib
import pandas as pd


MODEL_PATH = "models/product_recommendation_knn.pkl"
MATRIX_PATH = "models/customer_product_sparse.pkl"
CUSTOMER_MAP_PATH = "models/customer_to_index.pkl"
PRODUCT_IDS_PATH = "models/product_ids.pkl"
LOOKUP_PATH = "data/processed/product_lookup.csv"


def load_recommendation_system():

    model = joblib.load(MODEL_PATH)

    customer_product_matrix = joblib.load(
        MATRIX_PATH
    )

    customer_to_index = joblib.load(
        CUSTOMER_MAP_PATH
    )

    product_ids = joblib.load(
        PRODUCT_IDS_PATH
    )

    product_lookup = pd.read_csv(
        LOOKUP_PATH
    )

    # Make product ID column consistent
    if "Product ID" not in product_lookup.columns:

        if "product_id" in product_lookup.columns:

            product_lookup = product_lookup.rename(
                columns={
                    "product_id": "Product ID"
                }
            )

    return (
        model,
        customer_product_matrix,
        customer_to_index,
        product_ids,
        product_lookup
    )


def recommend_products(customer_id, top_n=5):

    (
        model,
        customer_product_matrix,
        customer_to_index,
        product_ids,
        product_lookup
    ) = load_recommendation_system()

    # ---------------------------------------------
    # Customer check
    # ---------------------------------------------

    if customer_id not in customer_to_index:

        return pd.DataFrame(
            columns=[
                "Product ID",
                "Category",
                "Similarity Score"
            ]
        )

    customer_index = customer_to_index[
        customer_id
    ]

    # ---------------------------------------------
    # Products purchased by customer
    # ---------------------------------------------

    purchased_products = (
        customer_product_matrix[
            customer_index
        ]
        .nonzero()[1]
    )

    if len(purchased_products) == 0:

        return pd.DataFrame(
            columns=[
                "Product ID",
                "Category",
                "Similarity Score"
            ]
        )

    # ---------------------------------------------
    # Product × Customer matrix
    # ---------------------------------------------

    product_customer_matrix = (
        customer_product_matrix.T.tocsr()
    )

    recommendations = {}

    # ---------------------------------------------
    # Similar product search
    # ---------------------------------------------

    for product_index in purchased_products:

        product_vector = (
            product_customer_matrix[
                product_index
            ]
        )

        n_neighbors = min(
            11,
            product_customer_matrix.shape[0]
        )

        distances, indices = model.kneighbors(
            product_vector,
            n_neighbors=n_neighbors
        )

        for distance, similar_product_index in zip(
            distances[0],
            indices[0]
        ):

            if similar_product_index in purchased_products:
                continue

            similarity_score = 1 / (
                1 + float(distance)
            )

            recommendations[
                similar_product_index
            ] = (
                recommendations.get(
                    similar_product_index,
                    0
                )
                + similarity_score
            )

    if not recommendations:

        return pd.DataFrame(
            columns=[
                "Product ID",
                "Category",
                "Similarity Score"
            ]
        )

    # ---------------------------------------------
    # Rank
    # ---------------------------------------------

    ranked_products = sorted(
        recommendations.items(),
        key=lambda x: x[1],
        reverse=True
    )

    ranked_products = ranked_products[
        :top_n
    ]

    results = []

    for product_index, score in ranked_products:

        product_id = product_ids[
            product_index
        ]

        results.append(
            {
                "Product ID": product_id,
                "Similarity Score": round(
                    score,
                    4
                )
            }
        )

    result = pd.DataFrame(
        results
    )

    # ---------------------------------------------
    # Category
    # ---------------------------------------------

    if (
        "Product ID" in product_lookup.columns
        and "product_category_name"
        in product_lookup.columns
    ):

        result = result.merge(
            product_lookup[
                [
                    "Product ID",
                    "product_category_name"
                ]
            ],
            on="Product ID",
            how="left"
        )

        result = result.rename(
            columns={
                "product_category_name":
                    "Category"
            }
        )

    else:

        result["Category"] = "Unknown"

    return result[
        [
            "Product ID",
            "Category",
            "Similarity Score"
        ]
    ]