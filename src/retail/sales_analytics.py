import os
import pandas as pd
import plotly.express as px


# ==================================================
# PATHS
# ==================================================

BASE_PATH = "data/raw/olist"
OUTPUT_PATH = "data/processed"

os.makedirs(OUTPUT_PATH, exist_ok=True)


# ==================================================
# LOAD OLIST DATASET
# ==================================================

print("\n" + "=" * 60)
print("OLIST SALES ANALYTICS")
print("=" * 60)

print("\nLoading Olist dataset...")


customers = pd.read_csv(
    f"{BASE_PATH}/olist_customers_dataset.csv"
)

orders = pd.read_csv(
    f"{BASE_PATH}/olist_orders_dataset.csv"
)

order_items = pd.read_csv(
    f"{BASE_PATH}/olist_order_items_dataset.csv"
)

payments = pd.read_csv(
    f"{BASE_PATH}/olist_order_payments_dataset.csv"
)

products = pd.read_csv(
    f"{BASE_PATH}/olist_products_dataset.csv"
)


print("\nDataset loaded successfully!")

print(
    "Customers:",
    customers.shape
)

print(
    "Orders:",
    orders.shape
)

print(
    "Order Items:",
    order_items.shape
)

print(
    "Payments:",
    payments.shape
)

print(
    "Products:",
    products.shape
)


# ==================================================
# MERGE DATA
# ==================================================

print("\nMerging datasets...")


sales = orders.merge(
    order_items,
    on="order_id",
    how="inner"
)


sales = sales.merge(
    payments,
    on="order_id",
    how="left"
)


sales = sales.merge(
    customers[
        [
            "customer_id",
            "customer_unique_id",
            "customer_state"
        ]
    ],
    on="customer_id",
    how="left"
)


print(
    "Merged Sales Shape:",
    sales.shape
)


# ==================================================
# BASIC SALES KPIs
# ==================================================

total_revenue = sales[
    "payment_value"
].sum()


total_orders = sales[
    "order_id"
].nunique()


total_customers = sales[
    "customer_unique_id"
].nunique()


average_order_value = (
    total_revenue / total_orders
    if total_orders > 0
    else 0
)


print("\n" + "=" * 60)
print("SALES KPIs")
print("=" * 60)


print(
    f"Total Revenue: ${total_revenue:,.2f}"
)


print(
    f"Total Orders: {total_orders:,}"
)


print(
    f"Total Customers: {total_customers:,}"
)


print(
    f"Average Order Value: ${average_order_value:,.2f}"
)


# ==================================================
# TOP PRODUCTS
# ==================================================

top_products = (

    sales.groupby(
        "product_id"
    )[
        "order_item_id"
    ]

    .count()

    .sort_values(
        ascending=False
    )

    .head(10)

    .reset_index(
        name="Units Sold"
    )
)


print("\n" + "=" * 60)
print("TOP 10 PRODUCTS")
print("=" * 60)

print(
    top_products.to_string(
        index=False
    )
)


top_products.to_csv(
    f"{OUTPUT_PATH}/top_products.csv",
    index=False
)


# ==================================================
# DATE PROCESSING
# ==================================================

sales[
    "order_purchase_timestamp"
] = pd.to_datetime(
    sales[
        "order_purchase_timestamp"
    ],
    errors="coerce"
)


sales = sales.dropna(
    subset=[
        "order_purchase_timestamp"
    ]
)


# ==================================================
# MONTHLY SALES
# ==================================================

sales["Month"] = (
    sales[
        "order_purchase_timestamp"
    ]
    .dt
    .to_period("M")
    .astype(str)
)


monthly_sales = (

    sales.groupby(
        "Month"
    )[
        "payment_value"
    ]

    .sum()

    .reset_index()
)


monthly_sales = monthly_sales.sort_values(
    "Month"
)


print("\n" + "=" * 60)
print("MONTHLY SALES")
print("=" * 60)

print(
    monthly_sales.tail(10)
    .to_string(index=False)
)


monthly_sales.to_csv(
    f"{OUTPUT_PATH}/monthly_sales.csv",
    index=False
)


# ==================================================
# REVENUE BY STATE
# ==================================================

state_sales = (

    sales.groupby(
        "customer_state"
    )[
        "payment_value"
    ]

    .sum()

    .reset_index()
    
    .sort_values(
        "payment_value",
        ascending=False
    )
)


state_sales.to_csv(
    f"{OUTPUT_PATH}/state_sales.csv",
    index=False
)


# ==================================================
# FINAL SUCCESS
# ==================================================

print("\n" + "=" * 60)
print("SALES ANALYTICS COMPLETED")
print("=" * 60)


print(
    "\nSaved files:"
)

print(
    "✓ data/processed/monthly_sales.csv"
)

print(
    "✓ data/processed/top_products.csv"
)

print(
    "✓ data/processed/state_sales.csv"
)


# ==================================================
# OPTIONAL VISUALIZATION
# ==================================================

fig = px.line(
    monthly_sales,
    x="Month",
    y="payment_value",
    markers=True,
    title="Monthly Revenue"
)

fig.update_layout(
    xaxis_title="Month",
    yaxis_title="Revenue"
)

fig.show()