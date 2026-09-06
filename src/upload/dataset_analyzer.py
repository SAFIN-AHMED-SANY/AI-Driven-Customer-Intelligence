import pandas as pd
import numpy as np


def analyze_dataset(df):
    """
    Automatically analyzes an uploaded dataset.
    """

    result = {}

    # Basic information
    result["rows"] = df.shape[0]
    result["columns"] = df.shape[1]

    # Column information
    result["columns_list"] = list(df.columns)

    # Data types
    result["data_types"] = (
        df.dtypes.astype(str)
        .reset_index()
    )

    result["data_types"].columns = [
        "Column",
        "Data Type"
    ]

    # Missing values
    missing = (
        df.isnull()
        .sum()
        .reset_index()
    )

    missing.columns = [
        "Column",
        "Missing Values"
    ]

    missing["Missing %"] = (
        missing["Missing Values"]
        / len(df)
        * 100
    ).round(2)

    result["missing"] = missing

    # Duplicate rows
    result["duplicates"] = int(
        df.duplicated().sum()
    )

    # Numeric columns
    result["numeric_columns"] = (
        df.select_dtypes(
            include=np.number
        ).columns.tolist()
    )

    # Categorical columns
    result["categorical_columns"] = (
        df.select_dtypes(
            include=["object", "category", "bool"]
        ).columns.tolist()
    )

    # Date-like columns
    date_columns = []

    for column in df.columns:

        if df[column].dtype == "object":

            sample = df[column].dropna()

            if len(sample) > 0:

                try:

                    converted = pd.to_datetime(
                        sample,
                        errors="coerce"
                    )

                    if (
                        converted.notna().mean()
                        >= 0.8
                    ):
                        date_columns.append(column)

                except Exception:
                    pass

    result["date_columns"] = date_columns

    # Numeric statistics
    if result["numeric_columns"]:

        result["statistics"] = (
            df[
                result["numeric_columns"]
            ]
            .describe()
            .T
            .reset_index()
        )

        result["statistics"] = (
            result["statistics"]
            .rename(
                columns={
                    "index": "Column"
                }
            )
        )

    else:

        result["statistics"] = pd.DataFrame()

    # Possible business columns
    column_names = [
        str(c).lower()
        for c in df.columns
    ]

    result["detected_features"] = {
        "customer": find_columns(
            df,
            [
                "customer",
                "customer_id",
                "customerid",
                "user",
                "user_id",
                "client"
            ]
        ),

        "sales": find_columns(
            df,
            [
                "sales",
                "revenue",
                "amount",
                "price",
                "sales_amount",
                "total"
            ]
        ),

        "product": find_columns(
            df,
            [
                "product",
                "product_id",
                "item",
                "sku"
            ]
        ),

        "churn": find_columns(
            df,
            [
                "churn",
                "churn_label",
                "churn_value"
            ]
        ),

        "date": result["date_columns"]
    }

    return result


def find_columns(df, keywords):

    matches = []

    for column in df.columns:

        column_lower = str(column).lower()

        for keyword in keywords:

            if keyword in column_lower:

                matches.append(column)

                break

    return matches


def get_dataset_type(df):

    columns = [
        str(c).lower()
        for c in df.columns
    ]

    customer_found = any(
        "customer" in c
        or "user" in c
        for c in columns
    )

    sales_found = any(
        "sales" in c
        or "revenue" in c
        or "amount" in c
        or "price" in c
        for c in columns
    )

    churn_found = any(
        "churn" in c
        for c in columns
    )

    product_found = any(
        "product" in c
        or "sku" in c
        for c in columns
    )

    if churn_found:

        return "Customer Churn Dataset"

    if customer_found and sales_found:

        return "Customer / Sales Dataset"

    if product_found and sales_found:

        return "Product / Sales Dataset"

    if sales_found:

        return "Sales Dataset"

    if customer_found:

        return "Customer Dataset"

    return "General Dataset"


def detect_dataset_type(df):
    """
    Detect the type of an uploaded dataset.
    Alias for get_dataset_type() so the Streamlit app
    can use a consistent function name.
    """
    return get_dataset_type(df)