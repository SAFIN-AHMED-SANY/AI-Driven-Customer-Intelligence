import pandas as pd
from prophet import Prophet
import matplotlib.pyplot as plt
import joblib

df = pd.read_csv("data/processed/monthly_sales.csv")

df = df.rename(columns={
    "Month": "ds",
    "payment_value": "y"
})

df["ds"] = pd.to_datetime(df["ds"])

model = Prophet()

model.fit(df)

future = model.make_future_dataframe(
    periods=12,
    freq="M"
)

forecast = model.predict(future)

print(
    forecast[
        [
            "ds",
            "yhat",
            "yhat_lower",
            "yhat_upper"
        ]
    ].tail(12)
)

fig = model.plot(forecast)

plt.title("12-Month Sales Forecast")

plt.show()

fig2 = model.plot_components(forecast)

plt.show()

joblib.dump(
    model,
    "models/demand_forecasting.pkl"
)

forecast.to_csv(
    "data/processed/sales_forecast.csv",
    index=False
)