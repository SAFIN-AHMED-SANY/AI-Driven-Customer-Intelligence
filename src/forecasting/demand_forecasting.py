import os
import pandas as pd
from prophet import Prophet
import matplotlib.pyplot as plt
import joblib


# ==================================================
# PATHS
# ==================================================

INPUT_PATH = (
    "data/processed/monthly_sales.csv"
)

MODEL_PATH = (
    "models/demand_forecasting.pkl"
)

OUTPUT_PATH = (
    "data/processed/sales_forecast.csv"
)


# ==================================================
# LOAD DATA
# ==================================================

print("\n" + "=" * 60)
print("DEMAND FORECASTING")
print("=" * 60)

print("\nLoading monthly sales data...")


df = pd.read_csv(
    INPUT_PATH
)


# ==================================================
# PREPARE DATA
# ==================================================

df = df.rename(
    columns={
        "Month": "ds",
        "payment_value": "y"
    }
)


df["ds"] = pd.to_datetime(
    df["ds"],
    errors="coerce"
)


df["y"] = pd.to_numeric(
    df["y"],
    errors="coerce"
)


df = df.dropna(
    subset=[
        "ds",
        "y"
    ]
)


df = df.sort_values(
    "ds"
)


print(
    "Historical observations:",
    len(df)
)


# ==================================================
# TRAIN PROPHET
# ==================================================

print("\nTraining Prophet model...")


model = Prophet(
    yearly_seasonality=True,
    weekly_seasonality=False,
    daily_seasonality=False
)


model.fit(
    df[
        [
            "ds",
            "y"
        ]
    ]
)


# ==================================================
# FUTURE DATA
# ==================================================

future = model.make_future_dataframe(
    periods=12,
    freq="ME"
)


# ==================================================
# FORECAST
# ==================================================

forecast = model.predict(
    future
)


# ==================================================
# DISPLAY FUTURE FORECAST
# ==================================================

future_forecast = forecast[
    [
        "ds",
        "yhat",
        "yhat_lower",
        "yhat_upper"
    ]
].tail(12)


print("\n" + "=" * 60)
print("NEXT 12 MONTH FORECAST")
print("=" * 60)


print(
    future_forecast.to_string(
        index=False
    )
)


# ==================================================
# SAVE MODEL
# ==================================================

joblib.dump(
    model,
    MODEL_PATH
)


# ==================================================
# SAVE FORECAST
# ==================================================

forecast.to_csv(
    OUTPUT_PATH,
    index=False
)


# ==================================================
# VISUALIZATION
# ==================================================

fig = model.plot(
    forecast
)

plt.title(
    "12-Month Sales Forecast"
)

plt.xlabel(
    "Date"
)

plt.ylabel(
    "Revenue"
)

plt.tight_layout()

plt.show()


# ==================================================
# COMPONENTS
# ==================================================

fig2 = model.plot_components(
    forecast
)

plt.tight_layout()

plt.show()


# ==================================================
# SUCCESS
# ==================================================

print("\n" + "=" * 60)
print("DEMAND FORECASTING COMPLETED")
print("=" * 60)


print(
    f"✓ Model saved: {MODEL_PATH}"
)

print(
    f"✓ Forecast saved: {OUTPUT_PATH}"
)