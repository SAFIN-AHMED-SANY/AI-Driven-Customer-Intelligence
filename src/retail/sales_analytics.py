import pandas as pd
import plotly.express as px

customers = pd.read_csv("data/raw/olist/customers.csv")

orders = pd.read_csv("data/raw/olist/orders.csv")

order_items = pd.read_csv("data/raw/olist/order_items.csv")

payments = pd.read_csv("data/raw/olist/payments.csv")

products = pd.read_csv("data/raw/olist/products.csv")


sales = orders.merge(order_items, on="order_id")

sales = sales.merge(payments, on="order_id")

sales = sales.merge(customers, on="customer_id")


total_revenue = sales["payment_value"].sum()

print("Total Revenue:", total_revenue)

total_orders = sales["order_id"].nunique()

print("Total Orders:", total_orders)


total_orders = sales["order_id"].nunique()

print("Total Orders:", total_orders)


total_customers = sales["customer_unique_id"].nunique()

print("Total Customers:", total_customers)


top_products = (

sales.groupby("product_id")

["order_item_id"]

.count()

.sort_values(ascending=False)

.head(10)

)

print(top_products)


sales["order_purchase_timestamp"] = pd.to_datetime(

sales["order_purchase_timestamp"]

)

sales["Month"] = sales["order_purchase_timestamp"].dt.to_period("M")

monthly_sales = (

sales.groupby("Month")

["payment_value"]

.sum()

.reset_index()

)

monthly_sales["Month"] = monthly_sales["Month"].astype(str)


fig = px.line(

monthly_sales,

x="Month",

y="payment_value",

title="Monthly Revenue"

)

fig.show()


state_sales = (

sales.groupby("customer_state")

["payment_value"]

.sum()

.reset_index()

)

fig = px.bar(

state_sales,

x="customer_state",

y="payment_value",

title="Revenue by State"

)

fig.show()


monthly_sales.to_csv(

"data/processed/monthly_sales.csv",

index=False

)
