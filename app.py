import streamlit as st
import pandas as pd
import plotly.express as px
import joblib

from src.recommendation.recommend import recommend_products
from src.models.churn_explainer import explain_churn
from src.dashboard.executive_dashboard import (
    load_customer_data,
    get_dashboard_metrics
)
from src.upload.dataset_analyzer import (
    analyze_dataset,
    get_dataset_type
)

from src.upload.dataset_analyzer import (
    analyze_dataset,
    detect_dataset_type
)

# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="AI Business Intelligence",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# CUSTOM CSS
# ============================================================

st.markdown(
    """
    <style>

    .main {
        padding-top: 1rem;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    .dashboard-title {
        font-size: 36px;
        font-weight: 700;
        margin-bottom: 5px;
    }

    .dashboard-subtitle {
        font-size: 17px;
        color: #6b7280;
        margin-bottom: 25px;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.title("🤖 AI Business Intelligence")

st.sidebar.markdown("### Navigation")

page = st.sidebar.radio(
    "Select Module",
    [
        "📊 Executive Dashboard",
        "🏠 Overview",
        "👥 Customer Segmentation",
        "⚠️ Churn Prediction",
        "💎 Customer Value",
        "📈 Sales Analytics",
        "🔮 Demand Forecast",
        "🛒 Recommendations",
        "📁 Upload Dataset",
    ]
)

st.sidebar.divider()

st.sidebar.caption(
    "AI-Driven Customer Intelligence "
    "& Predictive Retail Analytics Platform"
)


# ============================================================
# UPLOAD & ANALYZE DATASET
# ============================================================

if page == "📁 Upload Dataset":

    st.title("📂 Upload & Analyze Your Dataset")

    st.write(
        "Upload a CSV dataset and the platform will "
        "automatically analyze its structure, quality, "
        "columns and business characteristics."
    )

    st.divider()

    uploaded_file = st.file_uploader(
        "Upload CSV Dataset",
        type=["csv"]
    )

    if uploaded_file is not None:

        try:

            # ------------------------------------------------
            # LOAD DATASET
            # ------------------------------------------------

            df_uploaded = pd.read_csv(
                uploaded_file
            )

            st.success(
                "Dataset uploaded successfully!"
            )

            st.divider()

            # ------------------------------------------------
            # DATASET TYPE
            # ------------------------------------------------

            dataset_type = get_dataset_type(
                df_uploaded
            )

            st.subheader(
                "🤖 Detected Dataset Type"
            )

            st.info(dataset_type)

            # ------------------------------------------------
            # BASIC INFORMATION
            # ------------------------------------------------

            st.subheader(
                "📊 Dataset Overview"
            )

            col1, col2, col3, col4 = st.columns(4)

            with col1:

                st.metric(
                    "Rows",
                    f"{df_uploaded.shape[0]:,}"
                )

            with col2:

                st.metric(
                    "Columns",
                    df_uploaded.shape[1]
                )

            with col3:

                st.metric(
                    "Missing Values",
                    f"{df_uploaded.isnull().sum().sum():,}"
                )

            with col4:

                st.metric(
                    "Duplicate Rows",
                    f"{df_uploaded.duplicated().sum():,}"
                )

            st.divider()

            # ------------------------------------------------
            # ANALYZE
            # ------------------------------------------------

            analysis = analyze_dataset(
                df_uploaded
            )

            # ------------------------------------------------
            # DATA PREVIEW
            # ------------------------------------------------

            st.subheader(
                "👀 Dataset Preview"
            )

            st.dataframe(
                df_uploaded.head(100),
                width="stretch",
                hide_index=True
            )

            # ------------------------------------------------
            # DATA TYPES
            # ------------------------------------------------

            st.subheader(
                "🧩 Column Information"
            )

            st.dataframe(
                analysis["data_types"],
                width="stretch",
                hide_index=True
            )

            # ------------------------------------------------
            # MISSING VALUES
            # ------------------------------------------------

            st.subheader(
                "⚠️ Missing Value Analysis"
            )

            missing_df = analysis["missing"]

            missing_only = missing_df[
                missing_df["Missing Values"] > 0
            ]

            if missing_only.empty:

                st.success(
                    "No missing values found."
                )

            else:

                st.dataframe(
                    missing_only,
                    width="stretch",
                    hide_index=True
                )

                chart_missing = (
                    missing_only
                    .sort_values(
                        "Missing Values",
                        ascending=False
                    )
                    .head(20)
                )

                fig_missing = px.bar(
                    chart_missing,
                    x="Column",
                    y="Missing Values",
                    title="Missing Values by Column"
                )

                st.plotly_chart(
                    fig_missing,
                    width="stretch"
                )

            # ------------------------------------------------
            # STATISTICS
            # ------------------------------------------------

            if not analysis[
                "statistics"
            ].empty:

                st.subheader(
                    "📈 Numerical Statistics"
                )

                st.dataframe(
                    analysis["statistics"].round(2),
                    width="stretch",
                    hide_index=True
                )

            # ------------------------------------------------
            # NUMERIC DISTRIBUTION
            # ------------------------------------------------

            numeric_columns = (
                analysis[
                    "numeric_columns"
                ]
            )

            if numeric_columns:

                st.subheader(
                    "📊 Numeric Data Visualization"
                )

                selected_numeric = st.selectbox(
                    "Select a numeric column",
                    numeric_columns
                )

                fig_hist = px.histogram(
                    df_uploaded,
                    x=selected_numeric,
                    title=(
                        f"Distribution of "
                        f"{selected_numeric}"
                    ),
                    nbins=30
                )

                st.plotly_chart(
                    fig_hist,
                    width="stretch"
                )

            # ------------------------------------------------
            # CATEGORICAL ANALYSIS
            # ------------------------------------------------

            categorical_columns = (
                analysis[
                    "categorical_columns"
                ]
            )

            if categorical_columns:

                st.subheader(
                    "🏷️ Categorical Analysis"
                )

                selected_category = st.selectbox(
                    "Select a categorical column",
                    categorical_columns
                )

                category_counts = (
                    df_uploaded[
                        selected_category
                    ]
                    .astype(str)
                    .value_counts()
                    .head(20)
                    .reset_index()
                )

                category_counts.columns = [
                    selected_category,
                    "Count"
                ]

                fig_category = px.bar(
                    category_counts,
                    x=selected_category,
                    y="Count",
                    title=(
                        f"Top Values in "
                        f"{selected_category}"
                    )
                )

                st.plotly_chart(
                    fig_category,
                    width="stretch"
                )

            # ------------------------------------------------
            # CORRELATION
            # ------------------------------------------------

            if len(numeric_columns) >= 2:

                st.subheader(
                    "🔗 Correlation Analysis"
                )

                correlation = (
                    df_uploaded[
                        numeric_columns
                    ]
                    .corr()
                )

                fig_corr = px.imshow(
                    correlation,
                    text_auto=True,
                    title="Correlation Matrix"
                )

                st.plotly_chart(
                    fig_corr,
                    width="stretch"
                )

            # ------------------------------------------------
            # BUSINESS FEATURE DETECTION
            # ------------------------------------------------

            st.subheader(
                "🤖 Business Feature Detection"
            )

            detected = analysis[
                "detected_features"
            ]

            feature_col1, feature_col2 = (
                st.columns(2)
            )

            with feature_col1:

                st.write(
                    "**Customer Columns**"
                )

                st.write(
                    detected["customer"]
                    if detected["customer"]
                    else "Not detected"
                )

                st.write(
                    "**Sales / Revenue Columns**"
                )

                st.write(
                    detected["sales"]
                    if detected["sales"]
                    else "Not detected"
                )

                st.write(
                    "**Product Columns**"
                )

                st.write(
                    detected["product"]
                    if detected["product"]
                    else "Not detected"
                )

            with feature_col2:

                st.write(
                    "**Churn Columns**"
                )

                st.write(
                    detected["churn"]
                    if detected["churn"]
                    else "Not detected"
                )

                st.write(
                    "**Date Columns**"
                )

                st.write(
                    detected["date"]
                    if detected["date"]
                    else "Not detected"
                )

            st.divider()

            # ------------------------------------------------
            # AI MODULE AVAILABILITY
            # ------------------------------------------------

            st.subheader(
                "🧠 Available AI Analysis"
            )

            if detected["churn"]:

                st.success(
                    "✓ Churn-related analysis detected"
                )

            if detected["customer"]:

                st.success(
                    "✓ Customer analysis detected"
                )

            if detected["sales"]:

                st.success(
                    "✓ Sales / Revenue analysis detected"
                )

            if detected["product"]:

                st.success(
                    "✓ Product analysis detected"
                )

            if detected["date"]:

                st.success(
                    "✓ Time-series / date analysis detected"
                )

            if not any([
                detected["churn"],
                detected["customer"],
                detected["sales"],
                detected["product"],
                detected["date"]
            ]):

                st.info(
                    "The dataset can still be analyzed "
                    "using general exploratory analysis."
                )

        except Exception as e:

            st.error(
                f"Dataset Analysis Error: {e}"
            )



# ============================================================
# EXECUTIVE DASHBOARD
# ============================================================

if page == "📊 Executive Dashboard":

    st.title(
        "📊 Executive Customer Intelligence Dashboard"
    )

    st.write(
        "A centralized view of customer behavior, "
        "churn risk, revenue and business performance."
    )

    st.divider()

    try:

        df = load_customer_data()

        metrics = get_dashboard_metrics(df)

        # ----------------------------------------------------
        # KPI ROW 1
        # ----------------------------------------------------

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "👥 Total Customers",
                f'{metrics["total_customers"]:,}'
            )

        with col2:
            st.metric(
                "⚠️ Churn Rate",
                f'{metrics["churn_rate"]:.2f}%'
            )

        with col3:
            st.metric(
                "💳 Avg Monthly Charges",
                f'${metrics["avg_monthly_charges"]:.2f}'
            )

        # ----------------------------------------------------
        # KPI ROW 2
        # ----------------------------------------------------

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "📅 Avg Tenure",
                f'{metrics["avg_tenure"]:.2f} months'
            )

        with col2:
            st.metric(
                "🚨 Churned Customers",
                f'{metrics["churned_customers"]:,}'
            )

        with col3:
            st.metric(
                "💰 Total Revenue",
                f'${metrics["total_revenue"]:,.2f}'
            )

        st.divider()

        # ----------------------------------------------------
        # CHURN DISTRIBUTION
        # ----------------------------------------------------

        st.subheader(
            "📊 Customer Churn Distribution"
        )

        churn_counts = (
            df["Churn Label"]
            .value_counts()
            .reset_index()
        )

        churn_counts.columns = [
            "Churn Status",
            "Customers"
        ]

        fig_churn = px.pie(
            churn_counts,
            names="Churn Status",
            values="Customers",
            hole=0.45,
            title="Churned vs Retained Customers"
        )

        st.plotly_chart(
            fig_churn,
            width="stretch"
        )

        # ----------------------------------------------------
        # CONTRACT VS CHURN
        # ----------------------------------------------------

        st.subheader(
            "📈 Contract Type vs Churn"
        )

        contract_churn = (
            pd.crosstab(
                df["Contract"],
                df["Churn Label"]
            )
            .reset_index()
        )

        available_churn_columns = [
            col for col in ["Yes", "No"]
            if col in contract_churn.columns
        ]

        fig_contract = px.bar(
            contract_churn,
            x="Contract",
            y=available_churn_columns,
            barmode="group",
            title="Churn by Contract Type"
        )

        st.plotly_chart(
            fig_contract,
            width="stretch"
        )

    except Exception as e:

        st.error(
            f"Executive Dashboard Error: {e}"
        )


# ============================================================
# OVERVIEW
# ============================================================

elif page == "🏠 Overview":

    st.markdown(
        '<div class="dashboard-title">'
        '🤖 AI-Driven Retail Intelligence Platform'
        '</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="dashboard-subtitle">'
        'Customer Intelligence & Predictive Retail Analytics'
        '</div>',
        unsafe_allow_html=True
    )

    # --------------------------------------------------------
    # LOAD KPI DATA
    # --------------------------------------------------------

    customer_count = "—"
    revenue = "—"
    vip_count = "—"

    try:

        customer_df = pd.read_csv(
            "data/processed/customer_segmented.csv"
        )

        customer_count = len(customer_df)

    except Exception:
        pass

    try:

        sales_df = pd.read_csv(
            "data/processed/monthly_sales.csv"
        )

        if "payment_value" in sales_df.columns:

            revenue_value = sales_df[
                "payment_value"
            ].sum()

            revenue = f"R$ {revenue_value:,.0f}"

    except Exception:
        pass

    try:

        clv_df = pd.read_csv(
            "data/processed/customer_clv.csv"
        )

        if "CustomerValue" in clv_df.columns:

            vip_count = (
                clv_df["CustomerValue"]
                .astype(str)
                .eq("VIP")
                .sum()
            )

    except Exception:
        pass

    # --------------------------------------------------------
    # KPI CARDS
    # --------------------------------------------------------

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        st.metric(
            "👥 Total Customers",
            f"{customer_count:,}"
            if isinstance(customer_count, int)
            else customer_count
        )

    with col2:

        st.metric(
            "💰 Total Revenue",
            revenue
        )

    with col3:

        st.metric(
            "⚠️ Churn Risk",
            "ML Model"
        )

    with col4:

        st.metric(
            "💎 VIP Customers",
            f"{vip_count:,}"
            if isinstance(vip_count, int)
            else vip_count
        )

    st.divider()

    # --------------------------------------------------------
    # SALES + SEGMENTS
    # --------------------------------------------------------

    col1, col2 = st.columns(2)

    with col1:

        st.subheader(
            "📈 Revenue Trend"
        )

        try:

            sales_df = pd.read_csv(
                "data/processed/monthly_sales.csv"
            )

            month_col = (
                "Month"
                if "Month" in sales_df.columns
                else sales_df.columns[0]
            )

            revenue_col = (
                "payment_value"
                if "payment_value" in sales_df.columns
                else sales_df.columns[1]
            )

            fig = px.line(
                sales_df,
                x=month_col,
                y=revenue_col,
                markers=True,
                title="Monthly Revenue"
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

        except Exception:

            st.info(
                "Sales data is not available yet."
            )

    with col2:

        st.subheader(
            "👥 Customer Segments"
        )

        try:

            segment_df = pd.read_csv(
                "data/processed/customer_segmented.csv"
            )

            segment_counts = (
                segment_df[
                    "CustomerSegment"
                ]
                .value_counts()
                .reset_index()
            )

            segment_counts.columns = [
                "Segment",
                "Customers"
            ]

            fig = px.bar(
                segment_counts,
                x="Segment",
                y="Customers",
                title="Customer Distribution"
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

        except Exception:

            st.info(
                "Segmentation data is not available."
            )

    # --------------------------------------------------------
    # PLATFORM CAPABILITIES
    # --------------------------------------------------------

    st.subheader(
        "🚀 Platform Capabilities"
    )

    col1, col2, col3 = st.columns(3)

    with col1:

        st.info(
            """
            **👥 Customer Intelligence**

            • Customer Segmentation  
            • Churn Prediction  
            • Customer Lifetime Value
            """
        )

    with col2:

        st.info(
            """
            **📊 Retail Analytics**

            • Sales Analytics  
            • Revenue Analysis  
            • Product Performance
            """
        )

    with col3:

        st.info(
            """
            **🤖 Predictive AI**

            • Demand Forecasting  
            • Product Recommendation  
            • Customer Risk Prediction
            """
        )


# ============================================================
# CUSTOMER SEGMENTATION
# ============================================================

elif page == "👥 Customer Segmentation":

    st.title(
        "👥 Customer Segmentation"
    )

    st.write(
        "AI-driven customer segmentation using K-Means clustering."
    )

    st.divider()

    try:

        segment_df = pd.read_csv(
            "data/processed/customer_segmented.csv"
        )

        # ----------------------------------------------------
        # KPI
        # ----------------------------------------------------

        total_customers = len(segment_df)

        total_segments = (
            segment_df["CustomerSegment"]
            .nunique()
        )

        avg_monthly = (
            segment_df["MonthlyCharges"]
            .mean()
        )

        avg_tenure = (
            segment_df["tenure"]
            .mean()
        )

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            st.metric(
                "👥 Customers",
                f"{total_customers:,}"
            )

        with c2:
            st.metric(
                "🎯 Segments",
                total_segments
            )

        with c3:
            st.metric(
                "💳 Avg Monthly Charges",
                f"${avg_monthly:.2f}"
            )

        with c4:
            st.metric(
                "📅 Avg Tenure",
                f"{avg_tenure:.1f} months"
            )

        st.divider()

        # ----------------------------------------------------
        # SEGMENT DISTRIBUTION
        # ----------------------------------------------------

        st.subheader(
            "📊 Customer Segment Distribution"
        )

        segment_counts = (
            segment_df[
                "CustomerSegment"
            ]
            .value_counts()
            .reset_index()
        )

        segment_counts.columns = [
            "CustomerSegment",
            "Customers"
        ]

        fig_segment = px.pie(
            segment_counts,
            names="CustomerSegment",
            values="Customers",
            hole=0.45,
            title="Customer Segments"
        )

        st.plotly_chart(
            fig_segment,
            width="stretch"
        )

        # ----------------------------------------------------
        # SEGMENT PROFILE
        # ----------------------------------------------------

        st.subheader(
            "📋 Segment Profile"
        )

        profile = (
            segment_df
            .groupby("CustomerSegment")
            .agg(
                Customers=(
                    "CustomerSegment",
                    "count"
                ),
                AvgTenure=(
                    "tenure",
                    "mean"
                ),
                AvgMonthlyCharges=(
                    "MonthlyCharges",
                    "mean"
                ),
                AvgTotalCharges=(
                    "TotalCharges",
                    "mean"
                )
            )
            .reset_index()
        )

        st.dataframe(
            profile.round(2),
            width="stretch",
            hide_index=True
        )

        # ----------------------------------------------------
        # BEHAVIOR
        # ----------------------------------------------------

        st.subheader(
            "📈 Customer Segment Behavior"
        )

        fig_scatter = px.scatter(
            segment_df,
            x="MonthlyCharges",
            y="TotalCharges",
            color="CustomerSegment",
            hover_data=["tenure"],
            title="Monthly Charges vs Total Charges"
        )

        st.plotly_chart(
            fig_scatter,
            width="stretch"
        )

        # ----------------------------------------------------
        # SEGMENT CHURN
        # ----------------------------------------------------

        if "Churn Value" in segment_df.columns:

            st.subheader(
                "⚠️ Churn by Customer Segment"
            )

            churn_segment = (
                segment_df
                .groupby("CustomerSegment")[
                    "Churn Value"
                ]
                .mean()
                .reset_index()
            )

            churn_segment["Churn Rate"] = (
                churn_segment["Churn Value"] * 100
            )

            fig_churn_segment = px.bar(
                churn_segment,
                x="CustomerSegment",
                y="Churn Rate",
                text="Churn Rate",
                title="Churn Rate by Customer Segment"
            )

            fig_churn_segment.update_traces(
                texttemplate="%{text:.1f}%",
                textposition="outside"
            )

            st.plotly_chart(
                fig_churn_segment,
                width="stretch"
            )

    except Exception as e:

        st.error(
            f"Segmentation Error: {e}"
        )


# ============================================================
# CHURN PREDICTION
# ============================================================

elif page == "⚠️ Churn Prediction":

    st.title(
        "⚠️ Customer Churn Prediction"
    )

    st.write(
        "Predict customer churn probability using the trained "
        "Random Forest model."
    )

    st.divider()

    st.subheader(
        "👤 Customer Information"
    )

    col1, col2, col3 = st.columns(3)

    with col1:

        tenure_months = st.number_input(
            "Tenure Months",
            min_value=0,
            max_value=100,
            value=12,
            step=1
        )

    with col2:

        monthly_charges = st.number_input(
            "Monthly Charges",
            min_value=0.0,
            value=70.0,
            step=1.0
        )

    with col3:

        total_charges = st.number_input(
            "Total Charges",
            min_value=0.0,
            value=840.0,
            step=10.0
        )

    st.divider()

    if st.button(
        "🔍 Predict Churn",
        width="stretch"
    ):

        try:

            model = joblib.load(
                "models/churn_prediction.pkl"
            )

            scaler = joblib.load(
                "models/scaler.pkl"
            )

            input_df = pd.DataFrame(
                {
                    "Tenure Months": [
                        tenure_months
                    ],
                    "Monthly Charges": [
                        monthly_charges
                    ],
                    "Total Charges": [
                        total_charges
                    ]
                }
            )

            input_scaled = scaler.transform(
                input_df
            )

            prediction = model.predict(
                input_scaled
            )[0]

            probability = model.predict_proba(
                input_scaled
            )[0][1]

            probability_percent = (
                probability * 100
            )

            # ------------------------------------------------
            # RESULT
            # ------------------------------------------------

            st.subheader(
                "🎯 Prediction Result"
            )

            col1, col2 = st.columns(2)

            with col1:

                st.metric(
                    "Churn Probability",
                    f"{probability_percent:.2f}%"
                )

            with col2:

                if probability_percent >= 70:

                    st.error(
                        "🚨 HIGH RISK"
                    )

                elif probability_percent >= 40:

                    st.warning(
                        "⚠️ MEDIUM RISK"
                    )

                else:

                    st.success(
                        "✅ LOW RISK"
                    )

            st.progress(
                float(probability)
            )

            if prediction == 1:

                st.error(
                    "The model predicts that this customer "
                    "is likely to churn."
                )

            else:

                st.success(
                    "The model predicts that this customer "
                    "is likely to stay."
                )

            # ------------------------------------------------
            # EXPLANATION
            # ------------------------------------------------

            st.divider()

            st.subheader(
                "🔎 Why did the model make this prediction?"
            )

            explanation = explain_churn(
                tenure_months,
                monthly_charges,
                total_charges,
                top_n=3
            )

            st.dataframe(
                explanation[
                    [
                        "Feature",
                        "SHAP Value",
                        "Impact",
                        "Direction"
                    ]
                ],
                width="stretch",
                hide_index=True
            )

            # ------------------------------------------------
            # SHAP CHART
            # ------------------------------------------------

            st.subheader(
                "📊 Churn Factor Analysis"
            )

            chart_df = explanation.copy()

            chart_df = chart_df.sort_values(
                "SHAP Value"
            )

            fig = px.bar(
                chart_df,
                x="SHAP Value",
                y="Feature",
                orientation="h",
                title="Factors Influencing Churn"
            )

            fig.update_layout(
                height=400
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

            # ------------------------------------------------
            # BUSINESS ACTION
            # ------------------------------------------------

            st.divider()

            st.subheader(
                "💡 Recommended Business Action"
            )

            if probability_percent >= 70:

                st.error(
                    """
                    🔴 High-risk customer

                    • Contact the customer immediately  
                    • Offer a personalized retention plan  
                    • Consider a discount or suitable package  
                    • Investigate possible service issues
                    """
                )

            elif probability_percent >= 40:

                st.warning(
                    """
                    🟡 Medium-risk customer

                    • Monitor customer activity  
                    • Send personalized offers  
                    • Improve customer engagement  
                    • Consider loyalty incentives
                    """
                )

            else:

                st.success(
                    """
                    🟢 Low-risk customer

                    • Maintain customer satisfaction  
                    • Continue loyalty campaigns  
                    • Explore cross-selling opportunities  
                    • Monitor future customer behavior
                    """
                )

        except Exception as e:

            st.error(
                f"Prediction Error: {e}"
            )


# ============================================================
# CUSTOMER VALUE / CLV
# ============================================================

elif page == "💎 Customer Value":

    st.title(
        "💎 Customer Value & CLV Analysis"
    )

    st.write(
        "Customer Lifetime Value based customer ranking "
        "and value classification."
    )

    st.divider()

    try:

        clv_df = pd.read_csv(
            "data/processed/customer_clv.csv"
        )

        total_customers = len(
            clv_df
        )

        avg_clv = (
            clv_df["CLV_Score"]
            .mean()
        )

        vip_count = (
            clv_df["CustomerValue"]
            .eq("VIP")
            .sum()
        )

        high_value_count = (
            clv_df["CustomerValue"]
            .isin(
                [
                    "High Value",
                    "VIP"
                ]
            )
            .sum()
        )

        c1, c2, c3, c4 = st.columns(4)

        with c1:

            st.metric(
                "👥 Customers",
                f"{total_customers:,}"
            )

        with c2:

            st.metric(
                "💎 Average CLV",
                f"{avg_clv:.2f}"
            )

        with c3:

            st.metric(
                "👑 VIP Customers",
                f"{vip_count:,}"
            )

        with c4:

            st.metric(
                "⭐ High-Value Customers",
                f"{high_value_count:,}"
            )

        st.divider()

        # ----------------------------------------------------
        # VALUE DISTRIBUTION
        # ----------------------------------------------------

        st.subheader(
            "📊 Customer Value Distribution"
        )

        value_counts = (
            clv_df["CustomerValue"]
            .value_counts()
            .reset_index()
        )

        value_counts.columns = [
            "CustomerValue",
            "Customers"
        ]

        fig_value = px.bar(
            value_counts,
            x="CustomerValue",
            y="Customers",
            text="Customers",
            title="Customers by Value Category"
        )

        fig_value.update_traces(
            textposition="outside"
        )

        st.plotly_chart(
            fig_value,
            width="stretch"
        )

        # ----------------------------------------------------
        # CLV DISTRIBUTION
        # ----------------------------------------------------

        st.subheader(
            "📈 CLV Score Distribution"
        )

        fig_clv = px.histogram(
            clv_df,
            x="CLV_Score",
            nbins=40,
            title="Customer Lifetime Value Distribution"
        )

        st.plotly_chart(
            fig_clv,
            width="stretch"
        )

        # ----------------------------------------------------
        # TOP CUSTOMERS
        # ----------------------------------------------------

        st.subheader(
            "👑 Top 10 High-Value Customers"
        )

        top_df = clv_df.sort_values(
            "CLV_Score",
            ascending=False
        ).head(10)

        top_columns = [
            col for col in [
                "customerID",
                "CLV_Score",
                "CustomerValue",
                "CustomerSegment"
            ]
            if col in top_df.columns
        ]

        st.dataframe(
            top_df[top_columns].round(2),
            width="stretch",
            hide_index=True
        )

        # ----------------------------------------------------
        # SEGMENT VS VALUE
        # ----------------------------------------------------

        if "CustomerSegment" in clv_df.columns:

            st.subheader(
                "🎯 Customer Segment vs Value"
            )

            segment_value = pd.crosstab(
                clv_df["CustomerSegment"],
                clv_df["CustomerValue"]
            )

            fig_segment_value = px.bar(
                segment_value,
                barmode="group",
                title="Customer Segment vs Value Category"
            )

            st.plotly_chart(
                fig_segment_value,
                width="stretch"
            )

    except Exception as e:

        st.error(
            f"Customer Value Error: {e}"
        )


# ============================================================
# SALES ANALYTICS
# ============================================================

elif page == "📈 Sales Analytics":

    st.title(
        "📈 Sales Analytics"
    )

    st.write(
        "Historical revenue and sales performance analysis."
    )

    st.divider()

    try:

        sales_df = pd.read_csv(
            "data/processed/monthly_sales.csv"
        )

        sales_df.columns = [
            str(col).strip()
            for col in sales_df.columns
        ]

        if "Month" in sales_df.columns:
            month_col = "Month"
        elif "month" in sales_df.columns:
            month_col = "month"
        else:
            month_col = sales_df.columns[0]

        if "payment_value" in sales_df.columns:
            revenue_col = "payment_value"
        elif "Revenue" in sales_df.columns:
            revenue_col = "Revenue"
        elif "revenue" in sales_df.columns:
            revenue_col = "revenue"
        else:
            revenue_col = sales_df.columns[1]

        sales_df[revenue_col] = pd.to_numeric(
            sales_df[revenue_col],
            errors="coerce"
        )

        sales_df = sales_df.dropna(
            subset=[revenue_col]
        )

        total_revenue = (
            sales_df[revenue_col]
            .sum()
        )

        average_monthly_revenue = (
            sales_df[revenue_col]
            .mean()
        )

        highest_month_revenue = (
            sales_df[revenue_col]
            .max()
        )

        number_of_months = len(
            sales_df
        )

        c1, c2, c3, c4 = st.columns(4)

        with c1:

            st.metric(
                "💰 Total Revenue",
                f"${total_revenue:,.2f}"
            )

        with c2:

            st.metric(
                "📊 Avg Monthly Revenue",
                f"${average_monthly_revenue:,.2f}"
            )

        with c3:

            st.metric(
                "🏆 Highest Monthly Revenue",
                f"${highest_month_revenue:,.2f}"
            )

        with c4:

            st.metric(
                "📅 Months Analyzed",
                number_of_months
            )

        st.divider()

        # ----------------------------------------------------
        # TREND
        # ----------------------------------------------------

        st.subheader(
            "📈 Monthly Revenue Trend"
        )

        fig_sales = px.line(
            sales_df,
            x=month_col,
            y=revenue_col,
            markers=True,
            title="Monthly Revenue Performance"
        )

        fig_sales.update_layout(
            xaxis_title="Month",
            yaxis_title="Revenue"
        )

        st.plotly_chart(
            fig_sales,
            width="stretch"
        )

        # ----------------------------------------------------
        # BAR
        # ----------------------------------------------------

        st.subheader(
            "📊 Monthly Revenue Comparison"
        )

        fig_bar = px.bar(
            sales_df,
            x=month_col,
            y=revenue_col,
            title="Revenue by Month"
        )

        st.plotly_chart(
            fig_bar,
            width="stretch"
        )

        # ----------------------------------------------------
        # TABLE
        # ----------------------------------------------------

        st.subheader(
            "📋 Monthly Sales Data"
        )

        st.dataframe(
            sales_df,
            width="stretch",
            hide_index=True
        )

    except Exception as e:

        st.error(
            f"Sales Analytics Error: {e}"
        )


# ============================================================
# DEMAND FORECAST
# ============================================================

elif page == "🔮 Demand Forecast":

    st.title(
        "🔮 Demand Forecasting"
    )

    st.write(
        "Time-series based future demand and revenue forecasting."
    )

    st.divider()

    try:

        forecast_df = pd.read_csv(
            "data/processed/sales_forecast.csv"
        )

        # ----------------------------------------------------
        # DATE
        # ----------------------------------------------------

        if "ds" in forecast_df.columns:

            forecast_df["ds"] = pd.to_datetime(
                forecast_df["ds"],
                errors="coerce"
            )

            date_col = "ds"

        elif "Date" in forecast_df.columns:

            forecast_df["Date"] = pd.to_datetime(
                forecast_df["Date"],
                errors="coerce"
            )

            date_col = "Date"

        else:

            date_col = forecast_df.columns[0]

        # ----------------------------------------------------
        # FORECAST COLUMN
        # ----------------------------------------------------

        if "yhat" in forecast_df.columns:

            forecast_col = "yhat"

        elif "Forecast" in forecast_df.columns:

            forecast_col = "Forecast"

        elif "forecast" in forecast_df.columns:

            forecast_col = "forecast"

        else:

            numeric_columns = (
                forecast_df
                .select_dtypes(
                    include="number"
                )
                .columns
            )

            forecast_col = numeric_columns[-1]

        forecast_df[forecast_col] = pd.to_numeric(
            forecast_df[forecast_col],
            errors="coerce"
        )

        forecast_df = forecast_df.dropna(
            subset=[
                date_col,
                forecast_col
            ]
        )

        average_forecast = (
            forecast_df[forecast_col]
            .mean()
        )

        maximum_forecast = (
            forecast_df[forecast_col]
            .max()
        )

        minimum_forecast = (
            forecast_df[forecast_col]
            .min()
        )

        forecast_periods = len(
            forecast_df
        )

        c1, c2, c3, c4 = st.columns(4)

        with c1:

            st.metric(
                "🔮 Avg Forecast",
                f"{average_forecast:,.2f}"
            )

        with c2:

            st.metric(
                "📈 Maximum Forecast",
                f"{maximum_forecast:,.2f}"
            )

        with c3:

            st.metric(
                "📉 Minimum Forecast",
                f"{minimum_forecast:,.2f}"
            )

        with c4:

            st.metric(
                "📅 Forecast Periods",
                forecast_periods
            )

        st.divider()

        # ----------------------------------------------------
        # CHART
        # ----------------------------------------------------

        st.subheader(
            "🔮 Future Demand Forecast"
        )

        fig_forecast = px.line(
            forecast_df,
            x=date_col,
            y=forecast_col,
            markers=True,
            title="Demand / Revenue Forecast"
        )

        fig_forecast.update_layout(
            xaxis_title="Date",
            yaxis_title="Forecast"
        )

        st.plotly_chart(
            fig_forecast,
            width="stretch"
        )

        # ----------------------------------------------------
        # TABLE
        # ----------------------------------------------------

        st.subheader(
            "📋 Forecast Results"
        )

        st.dataframe(
            forecast_df.tail(12),
            width="stretch",
            hide_index=True
        )

    except Exception as e:

        st.error(
            f"Demand Forecast Error: {e}"
        )


# ============================================================
# PRODUCT RECOMMENDATIONS
# ============================================================

elif page == "🛒 Recommendations":

    st.title(
        "🛒 Personalized Product Recommendations"
    )

    st.write(
        "AI-powered product recommendations based on "
        "customer purchasing behavior."
    )

    st.divider()

    st.subheader(
        "👤 Customer Recommendation"
    )

    customer_id = st.text_input(
        "Enter Customer ID",
        placeholder=(
            "Example: "
            "9ef432eb6251297304e76186b10a928d"
        )
    )

    top_n = st.slider(
        "Number of Recommendations",
        min_value=3,
        max_value=10,
        value=5
    )

    if st.button(
        "🤖 Generate Recommendations",
        type="primary",
        width="stretch"
    ):

        if not customer_id.strip():

            st.warning(
                "Please enter a Customer ID."
            )

        else:

            try:

                recommendations = recommend_products(
                    customer_id.strip(),
                    top_n
                )

                if recommendations.empty:

                    st.warning(
                        "No recommendations found "
                        "for this customer."
                    )

                else:

                    st.success(
                        "Recommendations generated successfully!"
                    )

                    # ------------------------------------------------
                    # RESULT TABLE
                    # ------------------------------------------------

                    st.subheader(
                        "🎯 Recommended Products"
                    )

                    display_df = (
                        recommendations.copy()
                    )

                    if "Similarity Score" in display_df.columns:

                        display_df[
                            "Similarity Score"
                        ] = display_df[
                            "Similarity Score"
                        ].round(4)

                    st.dataframe(
                        display_df,
                        width="stretch",
                        hide_index=True
                    )

                    # ------------------------------------------------
                    # SCORE CHART
                    # ------------------------------------------------

                    if "Similarity Score" in display_df.columns:

                        st.subheader(
                            "📊 Recommendation Score"
                        )

                        chart_df = (
                            display_df
                            .sort_values(
                                "Similarity Score"
                            )
                        )

                        fig = px.bar(
                            chart_df,
                            x="Similarity Score",
                            y="Product ID",
                            orientation="h",
                            title=(
                                "AI Product "
                                "Recommendation Score"
                            )
                        )

                        st.plotly_chart(
                            fig,
                            width="stretch"
                        )

            except Exception as e:

                st.error(
                    f"Recommendation Error: {e}"
                )


# ============================================================
# FOOTER
# ============================================================

st.sidebar.divider()

st.sidebar.caption(
    "© AI-Driven Customer Intelligence Platform"
)
