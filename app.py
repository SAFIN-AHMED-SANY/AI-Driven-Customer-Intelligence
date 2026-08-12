import streamlit as st
import pandas as pd


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="AI Retail Intelligence",
    page_icon="🤖",
    layout="wide"
)


# =========================================================
# MAIN TITLE
# =========================================================

st.title("🤖 AI-Driven Retail Intelligence Platform")

st.markdown(
    """
    ### Customer Intelligence & Predictive Retail Analytics

    An AI-powered platform for customer analytics,
    churn prediction, sales forecasting and
    personalized recommendations.
    """
)

st.divider()


# =========================================================
# SIDEBAR NAVIGATION
# =========================================================

st.sidebar.title("🧭 Navigation")

page = st.sidebar.radio(
    "Go to",
    [
        "Overview",
        "Customer Segmentation",
        "Churn Prediction",
        "Customer Value",
        "Sales Analytics",
        "Demand Forecast",
        "Recommendations"
    ]
)


# =========================================================
# OVERVIEW
# =========================================================

if page == "Overview":

    st.header("🏠 Overview")

    st.write(
        "Welcome to the AI-Driven Retail Intelligence Platform."
    )

    # -----------------------------------------------------
    # KPI CARDS
    # -----------------------------------------------------

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Total Customers",
            "—"
        )

    with col2:
        st.metric(
            "Total Revenue",
            "—"
        )

    with col3:
        st.metric(
            "Churn Risk",
            "—"
        )

    with col4:
        st.metric(
            "VIP Customers",
            "—"
        )

    st.divider()

    # -----------------------------------------------------
    # PLATFORM MODULES
    # -----------------------------------------------------

    st.subheader("📊 Platform Modules")

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("👥 Customer Intelligence")

        st.write(
            """
            • Customer Segmentation  
            • Churn Prediction  
            • Customer Lifetime Value  
            """
        )

    with col2:

        st.subheader("🛒 Retail Intelligence")

        st.write(
            """
            • Sales Analytics  
            • Demand Forecasting  
            • Product Recommendation  
            """
        )

    st.info(
        "Use the sidebar to explore the different modules."
    )


# =========================================================
# CUSTOMER SEGMENTATION
# =========================================================

elif page == "Customer Segmentation":

    st.header("👥 Customer Segmentation")

    st.write(
        "Customers are grouped based on their behavioral characteristics."
    )

    try:

        df = pd.read_csv(
            "data/processed/customer_segmented.csv"
        )

        st.success("Customer segmentation data loaded successfully.")

        st.dataframe(
            df.head(20),
            use_container_width=True
        )

    except FileNotFoundError:

        st.error(
            "Customer segmentation data not found."
        )


# =========================================================
# CHURN PREDICTION
# =========================================================

elif page == "Churn Prediction":

    st.header("⚠️ Customer Churn Prediction")

    st.write(
        "Identify customers who may be at risk of leaving."
    )

    st.info(
        "The trained machine learning model will be connected here."
    )


# =========================================================
# CUSTOMER VALUE / CLV
# =========================================================

elif page == "Customer Value":

    st.header("💎 Customer Lifetime Value")

    st.write(
        "Analyze customer value and identify high-value customers."
    )

    try:

        df = pd.read_csv(
            "data/processed/customer_clv.csv"
        )

        st.success("Customer CLV data loaded successfully.")

        st.dataframe(
            df.head(20),
            use_container_width=True
        )

    except FileNotFoundError:

        st.error(
            "CLV data not found."
        )


# =========================================================
# SALES ANALYTICS
# =========================================================

elif page == "Sales Analytics":

    st.header("📈 Retail Sales Analytics")

    st.write(
        "Analyze historical sales and revenue performance."
    )

    try:

        df = pd.read_csv(
            "data/processed/monthly_sales.csv"
        )

        st.success("Sales data loaded successfully.")

        if "Month" in df.columns:

            df["Month"] = df["Month"].astype(str)

            chart_data = df.set_index("Month")

            st.line_chart(
                chart_data
            )

        else:

            st.warning(
                "The 'Month' column was not found in the sales dataset."
            )

        st.dataframe(
            df,
            use_container_width=True
        )

    except FileNotFoundError:

        st.error(
            "Sales data not found."
        )


# =========================================================
# DEMAND FORECAST
# =========================================================

elif page == "Demand Forecast":

    st.header("🔮 Demand Forecast")

    st.write(
        "View predicted future sales using the forecasting model."
    )

    try:

        forecast = pd.read_csv(
            "data/processed/sales_forecast.csv"
        )

        st.success("Forecast data loaded successfully.")

        if "ds" in forecast.columns and "yhat" in forecast.columns:

            forecast["ds"] = pd.to_datetime(
                forecast["ds"]
            )

            chart_data = forecast.set_index("ds")["yhat"]

            st.line_chart(
                chart_data
            )

        else:

            st.warning(
                "Required forecast columns were not found."
            )

        st.dataframe(
            forecast.tail(12),
            use_container_width=True
        )

    except FileNotFoundError:

        st.error(
            "Forecast data not found."
        )


# =========================================================
# PRODUCT RECOMMENDATIONS
# =========================================================

elif page == "Recommendations":

    st.header("🛒 Product Recommendations")

    st.write(
        "Personalized product recommendations "
        "based on customer purchase behavior."
    )

    st.info(
        "Recommendation engine will be connected here."
    )