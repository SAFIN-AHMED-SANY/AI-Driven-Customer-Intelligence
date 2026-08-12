import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
import joblib

orders = pd.read_csv(
    "data/raw/olist/orders.csv"
)

order_items = pd.read_csv(
    "data/raw/olist/order_items.csv"
)

products = pd.read_csv(
    "data/raw/olist/products.csv"
)

orders = orders[
    orders["order_status"] == "delivered"
]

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
    on="order_id"
)

data = data.merge(
    products[
        [
            "product_id",
            "product_category_name"
        ]
    ],
    on="product_id",
    how="left"
)

data["product_category_name"] = (
    data["product_category_name"]
    .fillna("unknown")
)

customer_product = pd.crosstab(
    data["customer_id"],
    data["product_id"]
)

product_customer_matrix = customer_product.T

similarity = cosine_similarity(
    product_customer_matrix
)

similarity_df = pd.DataFrame(
    similarity,
    index=product_customer_matrix.index,
    columns=product_customer_matrix.index
)

def recommend_products(
    customer_id,
    top_n=5
):

    if customer_id not in customer_product.index:
        return []

    purchased_products = (
        customer_product
        .loc[customer_id]
    )

    purchased_products = (
        purchased_products[
            purchased_products > 0
        ]
        .index
        .tolist()
    )

    scores = {}

    for product in purchased_products:

        similar_products = (
            similarity_df[product]
            .sort_values(
                ascending=False
            )
        )

        for similar_product, score in similar_products.items():

            if similar_product in purchased_products:
                continue

            scores[similar_product] = (
                scores.get(
                    similar_product,
                    0
                ) + score
            )

    recommendations = sorted(
        scores.items(),
        key=lambda x: x[1],
        reverse=True
    )

    return recommendations[:top_n]

customer_id = customer_product.index[0]

recommendations = recommend_products(
    customer_id,
    top_n=5
)

print(
    "Customer:",
    customer_id
)

print(
    "Recommendations:"
)

for product, score in recommendations:

    print(
        product,
        "Score:",
        round(score, 4)
    )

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

    
for product, score in recommendations:

    category = product_lookup.loc[
        product,
        "product_category_name"
    ]

    print(
        category,
        "- Score:",
        round(score, 4)
    )


joblib.dump(
    similarity_df,
    "models/product_similarity.pkl"
)

joblib.dump(
    customer_product,
    "models/customer_product_matrix.pkl"
)

product_lookup.to_csv(
    "data/processed/product_lookup.csv"
)

