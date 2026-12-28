"""Match bilingual column names and prepare business fields."""
import re

import numpy as np
import pandas as pd


COLUMN_ALIASES = {
    "Order ID": [
        "order id", "order number", "orderid",
        "invoice id", "invoice number", "رقم الطلب"
    ],
    "Order Date": [
        "order date", "date", "transaction date",
        "sales date", "تاريخ الطلب", "التاريخ"
    ],
    "Ship Date": [
        "ship date", "shipping date", "تاريخ الشحن"
    ],
    "Customer ID": [
        "customer id", "customerid",
        "client id", "رقم العميل"
    ],
    "Customer Name": [
        "customer name", "client name", "اسم العميل"
    ],
    "Region": [
        "region", "area", "territory", "المنطقة"
    ],
    "Category": [
        "category", "product category", "الفئة"
    ],
    "Segment": ["segment", "customer segment", "شريحة العميل"],
    "Sub-Category": ["sub-category", "subcategory", "الفئة الفرعية"],
    "Product ID": ["product id", "sku", "رقم المنتج"],
    "Product Name": [
        "product name", "product", "item", "اسم المنتج"
    ],
    "Sales": [
        "sales", "revenue", "total revenue",
        "total sales", "sales amount", "المبيعات"
    ],
    "Profit": [
        "profit", "net profit", "الأرباح", "الربح"
    ],
    "Quantity": [
        "quantity", "qty", "units", "الكمية"
    ],
    "Discount": [
        "discount", "discount rate", "الخصم"
    ]
}

NUMERIC_COLUMNS = ["Sales", "Profit", "Quantity", "Discount"]


def normalize_name(value):
    return re.sub(
        r"[\W_]+",
        "",
        str(value).casefold()
    )


def normalize_data(data):

    data = data.copy()

    data.columns = (
        pd.Index(data.columns)
        .astype(str)
        .str.strip()
    )

    if data.columns.duplicated().any():
        raise ValueError(
            "Duplicate column names detected."
        )

    for column in data.columns:

        values = (
            data[column]
            .astype("string")
            .str.strip()
        )

        data[column] = values.mask(values.eq(""))

    return data


# Column mapping

def detect_column(columns, field):

    aliases = {
        normalize_name(name)
        for name in [field] + COLUMN_ALIASES[field]
    }

    matches = [
        column for column in columns
        if normalize_name(column) in aliases
    ]

    exact_matches = [
        column for column in matches
        if normalize_name(column) == normalize_name(field)
    ]

    if len(exact_matches) == 1:
        return exact_matches[0]

    return matches[0] if len(matches) == 1 else None


def parse_number(series, number_format="US"):

    values = series.astype("string").str.strip()

    if number_format == "EU":

        valid = values.str.fullmatch(
            r"[+-]?(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?",
            na=False
        )

        values = (
            values.where(valid)
            .str.replace(".", "", regex=False)
        )

        values = values.str.replace(
            ",",
            ".",
            regex=False
        )

    else:

        grouped = values.str.fullmatch(
            r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?",
            na=False
        )

        values = values.mask(
            grouped,
            values.str.replace(",", "", regex=False)
        )

    return (
        pd.to_numeric(values, errors="coerce")
        .astype("float64")
        .replace([np.inf, -np.inf], np.nan)
    )


def parse_date(series, date_format):

    values = series.astype("string").str.strip()

    iso_mask = values.str.match(
        r"^\d{4}-\d{2}-\d{2}",
        na=False
    )

    result = pd.Series(
        pd.NaT,
        index=series.index,
        dtype="datetime64[ns]"
    )

    if iso_mask.any():

        result.loc[iso_mask] = pd.to_datetime(
            values.loc[iso_mask],
            format="ISO8601",
            errors="coerce",
            utc=True
        ).dt.tz_localize(None)

    if (~iso_mask).any():

        other_dates = (
            values.loc[~iso_mask]
            .str.replace("-", "/", regex=False)
        )

        result.loc[~iso_mask] = pd.to_datetime(
            other_dates,
            format=date_format,
            errors="coerce"
        )

    return result


def prepare_data(
    raw_data,
    mapping,
    date_format,
    number_format="US"
):

    data = pd.DataFrame(index=raw_data.index)

    invalid_values = {}

    for field, source_column in mapping.items():

        original = raw_data[source_column]

        if field in NUMERIC_COLUMNS:

            converted = parse_number(
                original,
                number_format
            )

        elif field in ["Order Date", "Ship Date"]:

            converted = parse_date(
                original,
                date_format
            )

        else:

            converted = original.astype("string")

        data[field] = converted

        if field in NUMERIC_COLUMNS + [
            "Order Date",
            "Ship Date"
        ]:

            invalid_values[field] = int(
                (
                    original.notna()
                    & converted.isna()
                ).sum()
            )

    return data, invalid_values


# Data quality

def quality_summary(data):

    return pd.DataFrame({
        "Data Type": data.dtypes.astype(str),
        "Missing Values": data.isna().sum(),
        "Missing %": (
            data.isna().mean().mul(100).round(2)
        ),
        "Unique Values": data.nunique()
    })


def business_quality_checks(data):

    checks = {}

    if "Sales" in data:

        checks["Negative sales — review returns"] = int(
            data["Sales"].lt(0).sum()
        )

    if "Quantity" in data:

        checks["Non-positive quantity"] = int(
            data["Quantity"].le(0).sum()
        )

        checks["Non-integer quantity — review units"] = int(
            (data["Quantity"].dropna() % 1 != 0).sum()
        )

    if "Discount" in data:

        checks["Discount outside 0–1"] = int(
            (
                data["Discount"].lt(0)
                | data["Discount"].gt(1)
            ).sum()
        )

    if {"Order Date", "Ship Date"}.issubset(data.columns):

        checks["Shipping before order date"] = int(
            (
                data["Ship Date"] < data["Order Date"]
            ).sum()
        )

    return checks
