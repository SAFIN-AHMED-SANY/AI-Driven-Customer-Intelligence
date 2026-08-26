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
# SIDEBAR NAVIGATION
# =========================================================

st.sidebar.title("🤖 AI Retail Intelligence")

st.sidebar.markdown(
    "### Navigation"
)

page = st.sidebar.radio(
    "Select Module",
    [
        "🏠 Overview",
        "👥 Customer Segmentation",
        "⚠️ Churn Prediction",
        "💎 Customer Value",
        "📈 Sales Analytics",
        "🔮 Demand Forecast",
        "🛒 Recommendations"
    ]
)


# =========================================================
# OVERVIEW
# =========================================================

if page == "🏠 Overview":

    st.title(
        "🤖 AI-Driven Retail Intelligence Platform"
    )

    st.markdown(
        """
        ### Customer Intelligence & Predictive Retail Analytics

        An AI-powered platform for:

        - Customer Segmentation
        - Churn Prediction
        - Customer Lifetime Value
        - Sales Analytics
        - Demand Forecasting
        - Product Recommendation
        """
    )

    st.divider()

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

    st.subheader(
        "📊 Platform Modules"
    )

    col1, col2 = st.columns(2)

    with col1:

        st.info(
            """
            👥 Customer Intelligence

            • Customer Segmentation  
            • Churn Prediction  
            • Customer Lifetime Value
            """
        )

    with col2:

        st.success(
            """
            📈 Retail Intelligence

            • Sales Analytics  
            • Demand Forecasting  
            • Product Recommendation
            """
        )


# =========================================================
# CUSTOMER SEGMENTATION
# =========================================================

elif page == "👥 Customer Segmentation":

    st.title(
        "👥 Customer Segmentation"
    )

    st.write(
        "Analyze customers based on their behavioral characteristics."
    )

    file_path = (
        "data/processed/customer_segmented.csv"
    )

    try:

        df = pd.read_csv(file_path)

        st.success(
            f"Successfully loaded {len(df):,} customer records."
        )

        st.subheader(
            "Customer Segment Data"
        )

        st.dataframe(
            df.head(50),
            use_container_width=True
        )

        # Try to identify segment column automatically

        possible_columns = [
            "CustomerSegment",
            "Segment",
            "cluster",
            "Cluster",
            "segment"
        ]

        segment_column = None

        for column in possible_columns:

            if column in df.columns:
                segment_column = column
                break

        if segment_column:

            st.subheader(
                "📊 Segment Distribution"
            )

            segment_counts = (
                df[segment_column]
                .value_counts()
            )

            st.bar_chart(
                segment_counts
            )

        else:

            st.warning(
                "Segment column was not found in the dataset."
            )

    except FileNotFoundError:

        st.error(
            f"File not found: {file_path}"
        )


# =========================================================
# CHURN PREDICTION
# =========================================================

elif page == "⚠️ Churn Prediction":

    st.title(
        "⚠️ Customer Churn Prediction"
    )

    st.write(
        "Predict whether a customer is likely to leave the business."
    )

    st.divider()

    st.subheader(
        "Customer Information"
    )

    col1, col2 = st.columns(2)

    with col1:

        tenure = st.number_input(
            "Tenure (Months)",
            min_value=0,
            max_value=100,
            value=12
        )

    with col2:

        monthly_charges = st.number_input(
            "Monthly Charges",
            min_value=0.0,
            value=70.0
        )

    total_charges = st.number_input(
        "Total Charges",
        min_value=0.0,
        value=800.0
    )

    st.divider()

    if st.button(
        "🔮 Predict Churn",
        use_container_width=True
    ):

        st.info(
            "The churn model integration will be completed in the next step."
        )


# =========================================================
# CUSTOMER VALUE / CLV
# =========================================================

elif page == "💎 Customer Value":

    st.title(
        "💎 Customer Lifetime Value"
    )

    st.write(
        "Analyze the long-term value of customers."
    )

    file_path = (
        "data/processed/customer_clv.csv"
    )

    try:

        df = pd.read_csv(file_path)

        st.success(
            f"Successfully loaded {len(df):,} customer records."
        )

        st.dataframe(
            df.head(50),
            use_container_width=True
        )

    except FileNotFoundError:

        st.error(
            f"File not found: {file_path}"
        )


# =========================================================
# SALES ANALYTICS
# =========================================================

elif page == "📈 Sales Analytics":

    st.title(
        "📈 Sales Analytics"
    )

    st.write(
        "Analyze historical retail sales performance."
    )

    file_path = (
        "data/processed/monthly_sales.csv"
    )

    try:

        df = pd.read_csv(file_path)

        st.subheader(
            "Monthly Sales"
        )

        st.dataframe(
            df.head(20),
            use_container_width=True
        )

        # Try to find date/month column

        possible_date_columns = [
            "Month",
            "month",
            "date",
            "Date"
        ]

        date_column = None

        for column in possible_date_columns:

            if column in df.columns:
                date_column = column
                break

        if date_column:

            df[date_column] = pd.to_datetime(
                df[date_column],
                errors="coerce"
            )

            df = df.dropna(
                subset=[date_column]
            )

            numeric_columns = (
                df.select_dtypes(
                    include="number"
                ).columns
            )

            if len(numeric_columns) > 0:

                sales_column = numeric_columns[0]

                st.subheader(
                    "📊 Sales Trend"
                )

                chart_df = df[
                    [date_column, sales_column]
                ].set_index(
                    date_column
                )

                st.line_chart(
                    chart_df
                )

    except FileNotFoundError:

        st.error(
            f"File not found: {file_path}"
        )


# =========================================================
# DEMAND FORECAST
# =========================================================

elif page == "🔮 Demand Forecast":

    st.title(
        "🔮 Demand Forecast"
    )

    st.write(
        "Forecast future sales using time-series analysis."
    )

    file_path = (
        "data/processed/sales_forecast.csv"
    )

    try:

        forecast = pd.read_csv(
            file_path
        )

        st.success(
            "Forecast data loaded successfully."
        )

        st.dataframe(
            forecast.tail(20),
            use_container_width=True
        )

        if "ds" in forecast.columns:

            forecast["ds"] = pd.to_datetime(
                forecast["ds"],
                errors="coerce"
            )

            forecast = forecast.dropna(
                subset=["ds"]
            )

            if "yhat" in forecast.columns:

                chart_df = (
                    forecast[
                        ["ds", "yhat"]
                    ]
                    .set_index("ds")
                )

                st.subheader(
                    "📈 Sales Forecast"
                )

                st.line_chart(
                    chart_df
                )

    except FileNotFoundError:

        st.error(
            f"File not found: {file_path}"
        )


# =========================================================
# PRODUCT RECOMMENDATIONS
# =========================================================

elif page == "🛒 Recommendations":

    st.title(
        "🛒 Product Recommendations"
    )

    st.write(
        "Personalized product recommendations based on customer purchase behavior."
    )

    st.divider()

    st.info(
        "Recommendation engine integration will be completed in the next stage."
    )