import os
import pandas as pd
import joblib

from scipy.sparse import csr_matrix
from sklearn.neighbors import NearestNeighbors


# ==================================================
# 1. PATHS
# ==================================================

ORDERS_PATH = "data/raw/olist/orders.csv"
ORDER_ITEMS_PATH = "data/raw/olist/order_items.csv"
PRODUCTS_PATH = "data/raw/olist/products.csv"

MODEL_DIR = "models"
PROCESSED_DIR = "data/processed"

os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)


# ==================================================
# 2. LOAD DATA
# ==================================================

print("\n" + "=" * 65)
print("PRODUCT RECOMMENDATION SYSTEM")
print("=" * 65)

print("\nLoading Olist datasets...")

orders = pd.read_csv(ORDERS_PATH)

order_items = pd.read_csv(ORDER_ITEMS_PATH)

products = pd.read_csv(PRODUCTS_PATH)

print("Orders:", orders.shape)
print("Order Items:", order_items.shape)
print("Products:", products.shape)


# ==================================================
# 3. FILTER DELIVERED ORDERS
# ==================================================

orders = orders[
    orders["order_status"] == "delivered"
].copy()

print("\nDelivered orders:", len(orders))


# ==================================================
# 4. CREATE CUSTOMER-PRODUCT DATA
# ==================================================

data = orders[
    [
        "order_id",
        "customer_id"
    ]
].merge(
    order_items[
        [
            "order_id",
            "product_id"
        ]
    ],
    on="order_id",
    how="inner"
)

print(
    "Customer-product records:",
    len(data)
)


# ==================================================
# 5. REMOVE DUPLICATES
# ==================================================

data = data.drop_duplicates(
    [
        "customer_id",
        "product_id"
    ]
)

print(
    "Unique customer-product pairs:",
    len(data)
)


# ==================================================
# 6. CREATE INTEGER IDs
# ==================================================

customer_ids = data[
    "customer_id"
].unique()

product_ids = data[
    "product_id"
].unique()

customer_to_index = {
    customer_id: index
    for index, customer_id
    in enumerate(customer_ids)
}

product_to_index = {
    product_id: index
    for index, product_id
    in enumerate(product_ids)
}


# ==================================================
# 7. CREATE SPARSE MATRIX
# ==================================================

print("\nCreating sparse customer-product matrix...")

rows = data[
    "customer_id"
].map(customer_to_index).values

cols = data[
    "product_id"
].map(product_to_index).values

values = [1] * len(data)

customer_product_sparse = csr_matrix(
    (
        values,
        (rows, cols)
    ),
    shape=(
        len(customer_ids),
        len(product_ids)
    ),
    dtype="float32"
)

print(
    "Sparse matrix shape:",
    customer_product_sparse.shape
)

print(
    "Non-zero values:",
    customer_product_sparse.nnz
)


# ==================================================
# 8. PRODUCT-CUSTOMER MATRIX
# ==================================================

product_customer_sparse = (
    customer_product_sparse.T
)

print(
    "Product-customer matrix:",
    product_customer_sparse.shape
)


# ==================================================
# 9. TRAIN KNN
# ==================================================

print("\nTraining recommendation model...")

knn_model = NearestNeighbors(
    metric="cosine",
    algorithm="brute",
    n_neighbors=6,
    n_jobs=-1
)

knn_model.fit(
    product_customer_sparse
)

print(
    "Recommendation model trained successfully."
)


# ==================================================
# 10. PRODUCT LOOKUP
# ==================================================

product_lookup = (
    products[
        [
            "product_id",
            "product_category_name"
        ]
    ]
    .drop_duplicates(
        "product_id"
    )
    .set_index(
        "product_id"
    )
)


# ==================================================
# 11. RECOMMENDATION FUNCTION
# ==================================================

def recommend_products(
    customer_id,
    top_n=5
):

    if customer_id not in customer_to_index:

        return []

    customer_index = (
        customer_to_index[
            customer_id
        ]
    )

    purchased_indices = (
        customer_product_sparse[
            customer_index
        ]
        .indices
    )

    if len(purchased_indices) == 0:

        return []

    scores = {}

    for product_index in purchased_indices:

        product_vector = (
            product_customer_sparse[
                product_index
            ]
        )

        distances, indices = (
            knn_model.kneighbors(
                product_vector,
                n_neighbors=6
            )
        )

        for distance, similar_index in zip(
            distances[0],
            indices[0]
        ):

            if (
                similar_index
                in purchased_indices
            ):
                continue

            similarity_score = (
                1 - distance
            )

            similar_product_id = (
                product_ids[
                    similar_index
                ]
            )

            scores[
                similar_product_id
            ] = (
                scores.get(
                    similar_product_id,
                    0
                )
                + similarity_score
            )

    recommendations = sorted(
        scores.items(),
        key=lambda x: x[1],
        reverse=True
    )

    return recommendations[:top_n]


# ==================================================
# 12. TEST RECOMMENDATION
# ==================================================

print("\n" + "=" * 65)
print("TESTING RECOMMENDATION")
print("=" * 65)

test_customer = customer_ids[0]

recommendations = recommend_products(
    test_customer,
    top_n=5
)

print(
    "\nCustomer:",
    test_customer
)

if recommendations:

    print("\nRecommended Products:")

    for product_id, score in recommendations:

        if product_id in product_lookup.index:

            category = product_lookup.loc[
                product_id,
                "product_category_name"
            ]

        else:

            category = "Unknown"

        print(
            f"\nProduct ID: {product_id}"
        )

        print(
            f"Category: {category}"
        )

        print(
            f"Similarity Score: {score:.4f}"
        )

else:

    print(
        "No recommendations available."
    )


# ==================================================
# 13. SAVE MODEL
# ==================================================

joblib.dump(
    knn_model,
    "models/product_recommendation_knn.pkl"
)

print(
    "\nSaved: models/product_recommendation_knn.pkl"
)


# ==================================================
# 14. SAVE SPARSE MATRIX
# ==================================================

joblib.dump(
    customer_product_sparse,
    "models/customer_product_sparse.pkl"
)

print(
    "Saved: models/customer_product_sparse.pkl"
)


# ==================================================
# 15. SAVE IDs
# ==================================================

joblib.dump(
    customer_to_index,
    "models/customer_to_index.pkl"
)

joblib.dump(
    product_ids,
    "models/product_ids.pkl"
)

print(
    "Saved customer/product mappings."
)


# ==================================================
# 16. SAVE PRODUCT LOOKUP
# ==================================================

product_lookup.to_csv(
    "data/processed/product_lookup.csv"
)

print(
    "Saved: data/processed/product_lookup.csv"
)


# ==================================================
# 17. SUCCESS
# ==================================================

print("\n" + "=" * 65)
print("SUCCESS!")
print("=" * 65)

print(
    "\nProduct recommendation system "
    "completed successfully."
)