from pathlib import Path
from hashlib import sha256
from html import escape
from io import BytesIO
import os
import sys

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

# Streamlit adds app/ to the import path when launched by file name.
PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

load_dotenv(PROJECT_DIR / ".env")

from src.ai_assistant import METRIC_FIELDS, METRIC_LABELS, execute_analysis, plan_question
from src.data_cleaning import (
    COLUMN_ALIASES, business_quality_checks, detect_column, normalize_data,
    prepare_data, quality_summary,
)
from src.data_loader import read_csv, read_excel, safe_csv
from src.metrics import calculate_kpis, grouped_sum

DEMO_DATA = PROJECT_DIR / "examples" / "demo_sales.csv"


def create_mapping(data, dataset_key):

    mapping = {}
    columns = data.columns.tolist()

    with st.sidebar.expander(
        "Column Mapping",
        expanded=False
    ):

        st.caption(
            "Match dataset columns to business fields."
        )

        for field in COLUMN_ALIASES:

            detected = detect_column(columns, field)

            options = [None] + columns

            selected = st.selectbox(
                field,
                options,
                index=options.index(detected),
                format_func=lambda value: (
                    "Not available"
                    if value is None
                    else value
                ),
                key=f"{dataset_key}_mapping_{field}"
            )

            if selected is not None:
                mapping[field] = selected

    return mapping


def format_money(value, currency):

    if value is None or pd.isna(value):
        return "N/A"

    return f"{currency}{value:,.2f}"


def format_count(value):

    if value is None:
        return "N/A"

    return f"{value:,}"


def format_percent(value):

    if value is None or pd.isna(value):
        return "N/A"

    return f"{value:.2f}%"


# Dashboard visualization

def display_kpis(data, currency):

    kpis = calculate_kpis(data)

    first_row = st.columns(3)
    second_row = st.columns(3)

    first_row[0].metric(
        "Total Revenue",
        format_money(kpis["revenue"], currency)
    )

    first_row[1].metric(
        "Total Profit",
        format_money(kpis["profit"], currency)
    )

    first_row[2].metric(
        "Total Orders",
        format_count(kpis["orders"])
    )

    second_row[0].metric(
        "Total Customers",
        format_count(kpis["customers"])
    )

    second_row[1].metric(
        "Average Order Value",
        format_money(kpis["aov"], currency)
    )

    second_row[2].metric(
        "Profit Margin",
        format_percent(kpis["margin"])
    )

    for column in [
        "Sales",
        "Profit",
        "Order ID",
        "Customer ID"
    ]:

        if column in data:

            missing = int(
                data[column].isna().sum()
            )

            if missing:

                st.warning(
                    f"{column}: {missing:,} missing or invalid values. "
                    "Related sums or distinct counts may be incomplete."
                )

    st.caption(
        "N/A indicates an unavailable metric or insufficient valid data. "
        "AOV uses revenue from the selected rows divided by distinct "
        "orders in that selection."
    )


def display_charts(data):

    available = set(data.columns)

    left, right = st.columns(2)

    with left:

        if {"Order Date", "Sales"}.issubset(available):

            monthly_data = (
                data.dropna(subset=["Order Date"])
                .assign(
                    Month=lambda frame: (
                        frame["Order Date"]
                        .dt.to_period("M")
                        .dt.to_timestamp()
                    )
                )
                .groupby("Month")["Sales"]
                .sum(min_count=1)
                .dropna()
                .reset_index()
            )

            if not monthly_data.empty:

                fig = px.line(
                    monthly_data,
                    x="Month",
                    y="Sales",
                    markers=True,
                    title="Monthly Sales Trend"
                )

                st.plotly_chart(fig)

    with right:

        if {"Category", "Sales"}.issubset(available):

            category_sales = grouped_sum(
                data,
                "Category",
                "Sales"
            ).sort_values(
                "Sales",
                ascending=False
            )

            if not category_sales.empty:

                fig = px.bar(
                    category_sales,
                    x="Category",
                    y="Sales",
                    color="Category",
                    title="Sales by Category"
                )

                st.plotly_chart(fig)

    left, right = st.columns(2)

    with left:

        if {"Region", "Profit"}.issubset(available):

            region_profit = grouped_sum(
                data,
                "Region",
                "Profit"
            ).sort_values(
                "Profit",
                ascending=False
            )

            if not region_profit.empty:

                fig = px.bar(
                    region_profit,
                    x="Region",
                    y="Profit",
                    color="Profit",
                    title="Profit by Region"
                )

                st.plotly_chart(fig)

    with right:

        if {"Product Name", "Sales"}.issubset(available):

            top_products = grouped_sum(
                data,
                "Product Name",
                "Sales"
            ).nlargest(
                10,
                "Sales"
            ).sort_values(
                "Sales"
            )

            if not top_products.empty:

                fig = px.bar(
                    top_products,
                    x="Sales",
                    y="Product Name",
                    orientation="h",
                    title="Top 10 Products by Sales"
                )

                st.plotly_chart(fig)

    left, right = st.columns(2)

    with left:

        if {"Category", "Sales"}.issubset(available):

            category_sales = grouped_sum(
                data,
                "Category",
                "Sales"
            )

            if (
                not category_sales.empty
                and category_sales["Sales"].ge(0).all()
                and category_sales["Sales"].sum() > 0
            ):

                fig = px.pie(
                    category_sales,
                    names="Category",
                    values="Sales",
                    hole=0.45,
                    title="Sales Distribution"
                )

                st.plotly_chart(fig)

    with right:

        if {"Sales", "Profit"}.issubset(available):

            scatter_data = data.dropna(
                subset=["Sales", "Profit"]
            )

            if not scatter_data.empty:

                if len(scatter_data) > 10000:

                    scatter_data = scatter_data.sample(
                        10000,
                        random_state=42
                    )

                    st.caption(
                        "Scatter plot: 10,000-row sample."
                    )

                fig = px.scatter(
                    scatter_data,
                    x="Sales",
                    y="Profit",
                    color=(
                        "Category"
                        if (
                            "Category" in available
                            and scatter_data["Category"].notna().all()
                        )
                        else None
                    ),
                    title="Sales vs Profit"
                )

                st.plotly_chart(fig)

    numeric_data = data.select_dtypes(
        include="number"
    )

    valid_columns = [
        column for column in numeric_data.columns
        if numeric_data[column].nunique() > 1
    ]

    if len(valid_columns) >= 2:

        correlation = numeric_data[
            valid_columns
        ].corr(
            min_periods=3
        )

        if correlation.notna().any().any():

            fig = px.imshow(
                correlation,
                text_auto=".2f",
                color_continuous_scale="RdBu_r",
                zmin=-1,
                zmax=1,
                title="Correlation Heatmap"
            )

            st.plotly_chart(fig)

            st.caption(
                "Correlation indicates association, "
                "not causation."
            )


# Filters

def apply_filters(data, dataset_key):

    filtered = data.copy()

    st.sidebar.subheader("Filters")

    st.sidebar.caption(
        "Empty selection means all values. "
        "Active filters exclude missing values for that field."
    )

    for column in [
        "Region",
        "Category",
        "Segment",
        "Sub-Category"
    ]:

        if column in data:

            options = sorted(
                data[column]
                .dropna()
                .unique()
                .tolist()
            )

            selected = st.sidebar.multiselect(
                column,
                options,
                key=f"{dataset_key}_filter_{column}"
            )

            if selected:

                filtered = filtered[
                    filtered[column].isin(selected)
                ]

    if "Order Date" in data:

        years = sorted(
            data["Order Date"]
            .dropna()
            .dt.year
            .unique()
            .tolist()
        )

        selected_years = st.sidebar.multiselect(
            "Year",
            years,
            key=f"{dataset_key}_filter_year"
        )

        if selected_years:

            filtered = filtered[
                filtered["Order Date"]
                .dt.year
                .isin(selected_years)
            ]

    return filtered.copy()


# Business analysis

def display_business_analysis(data, currency):

    if {"Category", "Sales"}.issubset(data.columns):

        summary = grouped_sum(
            data,
            "Category",
            "Sales"
        ).sort_values(
            "Sales",
            ascending=False
        )

        if not summary.empty:

            best = summary.iloc[0]

            st.success(
                f"Highest revenue category: "
                f"{best['Category']} — "
                f"{format_money(best['Sales'], currency)}"
            )

            st.dataframe(
                summary,
                hide_index=True
            )

    if {"Product Name", "Profit"}.issubset(data.columns):

        product_profit = grouped_sum(
            data,
            "Product Name",
            "Profit"
        )

        loss_products = product_profit[
            product_profit["Profit"] < 0
        ].sort_values(
            "Profit"
        )

        if not loss_products.empty:

            st.warning(
                f"{len(loss_products):,} products have "
                "negative recorded total profit "
                "within the current selection."
            )

            st.dataframe(
                loss_products.head(10),
                hide_index=True
            )

    st.caption(
        "Group rankings reflect available values only; "
        "incomplete records may affect rankings."
    )

    st.caption(
        "Insights are descriptive and calculated from "
        "the selected dataset, not generated by AI."
    )


def download_csv(data, label, filename):

    st.download_button(
        label,
        data=safe_csv(data),
        file_name=filename,
        mime="text/csv",
        key=filename
    )


# AI result formatting

def format_ai_value(value, metric, currency):

    if value is None or pd.isna(value):
        return "N/A"

    if metric == "margin":
        return format_percent(value)

    if metric in [
        "revenue",
        "profit",
        "aov"
    ]:

        return format_money(
            value,
            currency
        )

    return (
        f"{value:,.2f}".rstrip("0").rstrip(".")
        if metric == "quantity"
        else f"{value:,.0f}"
    )


# AI assistant interface

def render_ai_assistant(
    data,
    currency,
    analysis_key
):

    st.subheader("DataMind AI Assistant")

    st.caption(
        "Arabic and English questions "
        "• Verified Python calculations"
    )

    st.caption(
        "The service receives your question and field names, "
        "not dataset rows. "
        "Do not enter private records in questions."
    )

    if data.empty:

        st.info("No records available.")

        return

    fingerprint = sha256(
        (analysis_key + str(currency)).encode()
        + pd.util.hash_pandas_object(
            data,
            index=True
        ).values.tobytes()
    ).hexdigest()

    state_key = "datamind_ai_result"

    saved = st.session_state.get(
        state_key
    )

    if saved and saved["scope"] != fingerprint:

        st.session_state.pop(
            state_key,
            None
        )

        saved = None

    if not os.getenv("GROQ_API_KEY"):
        st.info("The assistant needs a Groq API key. Dashboard filters and reports work without it.")
        return

    with st.form("datamind_ai_form"):

        question = st.text_input(
            "Ask about your data",
            placeholder="ما المنطقة الأكثر ربحًا؟",
            max_chars=500
        )

        submitted = st.form_submit_button(
            "Analyze",
            type="primary"
        )

    st.caption(
        "Examples: Total revenue "
        "• Profit by region "
        "• Monthly sales trend "
        "• Top 5 products by sales"
    )

    if submitted and question.strip():

        st.session_state.pop(
            state_key,
            None
        )

        saved = None

        try:

            with st.spinner(
                "Understanding question and calculating results..."
            ):

                plan = plan_question(
                    question.strip(),
                    data.columns
                )

                result = execute_analysis(
                    data,
                    plan
                )

            saved = {
                "scope": fingerprint,
                "question": question.strip(),
                "plan": plan,
                "result": result
            }

            st.session_state[state_key] = saved

        except ValueError as error:

            st.warning(str(error))

        except Exception as error:

            if getattr(
                error,
                "status_code",
                None
            ) == 429:

                st.warning(
                    "Free API limit reached. "
                    "Wait and try again later."
                )

            elif getattr(
                error,
                "status_code",
                None
            ) == 401:

                st.error(
                    "Groq authentication failed. "
                    "Check your API key."
                )

            else:

                st.error(
                    "AI request failed. "
                    "Check your connection, model, "
                    "and API configuration."
                )

    if not saved:

        return

    plan = saved["plan"]

    result = saved["result"]

    metric = plan["metric"]

    arabic = plan["language"] == "ar"

    label = METRIC_LABELS[metric][
        1 if arabic else 0
    ]

    st.write(saved["question"])

    st.caption(
        "Calculated from the current dashboard selection "
        "and question filters."
    )

    if result["table"] is None:

        st.metric(
            label,
            format_ai_value(
                result["value"],
                metric,
                currency
            )
        )

    else:

        chart_data = result["table"]

        if plan["operation"] in [
            "top",
            "bottom"
        ]:

            first = chart_data.iloc[0]

            amount = format_ai_value(
                first["Value"],
                metric,
                currency
            )

            st.metric(
                f"{label}: {first.iloc[0]}",
                amount
            )

            if (
                plan["limit"] == 1
                and len(chart_data) > 1
            ):

                st.info(
                    "Multiple groups share the same rank."
                )

        if plan["operation"] == "trend":

            st.line_chart(
                chart_data.set_index("Month")["Value"]
            )

        table = chart_data.copy()

        table["Value"] = table["Value"].map(
            lambda value: format_ai_value(
                value,
                metric,
                currency
            )
        )

        st.dataframe(
            table.rename(
                columns={"Value": label}
            ),
            hide_index=True
        )

    st.caption(
        f"Source fields: {', '.join(METRIC_FIELDS[metric])} "
        f"| Matching records: {result['rows']:,}"
    )

    with st.expander(
        "Verify interpreted question / Analysis Plan"
    ):

        st.json(plan)

        st.caption(
            "Review the metric, dimension and filters. "
            "AI may misunderstand an ambiguous question."
        )


# Executive reports

def build_report(data, source_name, currency):

    kpis = calculate_kpis(data)

    values = [
        (
            METRIC_LABELS[key][0],
            format_ai_value(
                kpis[key],
                key,
                currency
            )
        )
        for key in [
            "revenue",
            "profit",
            "orders",
            "customers",
            "aov",
            "margin"
        ]
    ]

    metrics = "".join(
        f"<div class='kpi'>"
        f"<small>{escape(label)}</small>"
        f"<strong>{escape(value)}</strong>"
        f"</div>"
        for label, value in values
    )

    quality = quality_summary(data)

    sections = []

    for dimension, metric, heading in [
        (
            "Category",
            "Sales",
            "Sales by category"
        ),
        (
            "Region",
            "Profit",
            "Profit by region"
        ),
        (
            "Product Name",
            "Profit",
            "Products with negative recorded profit"
        )
    ]:

        if {dimension, metric}.issubset(data.columns):

            summary = grouped_sum(
                data,
                dimension,
                metric
            )

            if dimension == "Product Name":

                summary = summary[
                    summary[metric] < 0
                ].sort_values(
                    metric
                ).head(10)

            else:

                summary = summary.sort_values(
                    metric,
                    ascending=False
                ).head(10)

            if not summary.empty:

                summary[metric] = summary[metric].map(
                    lambda value: format_money(
                        value,
                        currency
                    )
                )

                sections.append(
                    f"<h2>{escape(heading)}</h2>"
                    + summary.to_html(
                        index=False,
                        escape=True
                    )
                )

    if not sections:

        sections.append(
            "<p>No supported grouped business "
            "fields were available.</p>"
        )

    return (
        "<!doctype html>"
        "<html lang='en'>"
        "<meta charset='utf-8'>"
        "<title>DataMind AI Report</title>"

        "<style>"
        "body{font:14px Arial,sans-serif;"
        "color:#17243b;max-width:900px;"
        "margin:40px auto;padding:24px}"

        "h1{color:#163f7a;margin-bottom:4px}"

        "h2{font-size:19px;margin-top:28px}"

        ".grid{display:grid;"
        "grid-template-columns:repeat(3,1fr);gap:10px}"

        ".kpi{border:1px solid #ccd6e2;"
        "padding:14px;border-radius:8px}"

        "small,strong{display:block}"

        "strong{font-size:21px;margin-top:8px}"

        "table{width:100%;border-collapse:collapse;"
        "word-break:break-word}"

        "td,th{padding:8px;border-bottom:1px solid #ddd;"
        "text-align:left}"

        "th{background:#edf3fa}"

        "@media print{body{margin:0;padding:0}"
        ".kpi,tr{break-inside:avoid}"
        "h2{break-after:avoid}}"

        "</style>"

        "<h1>DataMind AI — Executive Report</h1>"

        "<p>Turn Data into Decisions.</p>"

        f"<p>Source: {escape(source_name)} "
        f"| Selected records: {len(data):,} "
        f"| Currency label: "
        f"{escape(currency or 'Unspecified')}</p>"

        f"<div class='grid'>{metrics}</div>"

        "<p>Totals and distinct counts reflect available values; "
        "incomplete fields can affect results. "
        "N/A means unavailable or undefined.</p>"

        + "".join(sections)

        + "<h2>Prepared record quality</h2>"

        + quality.to_html(escape=True)

        + "<h2>Recommendations</h2>"

        "<p>Review flagged missing values and negative-profit "
        "products before making business decisions. "
        "Group totals are descriptive, not causal evidence.</p>"

        "</html>"
    )


def render_report(
    data,
    source_name,
    currency
):

    st.subheader("Executive Report")

    if data.empty:

        st.info(
            "No records available for reporting."
        )

        return

    st.caption(
        "Download a print-ready report of the current "
        "filtered selection. Open it in your browser "
        "and choose Print / Save as PDF."
    )

    st.download_button(
        "Download Executive Report",

        data=build_report(
            data,
            source_name,
            currency
        ).encode("utf-8"),

        file_name="datamind_report.html",

        mime="text/html"
    )


# Main application

def main():

    st.set_page_config(
        page_title="DataMind AI",
        page_icon="📊",
        layout="wide"
    )

    st.title("📊 DataMind AI")

    st.caption("Explore sales, check data quality and export a report for your selection.")

    st.sidebar.header("DataMind AI")

    uploaded = st.sidebar.file_uploader(
        "Upload dataset",
        type=["csv", "xlsx"]
    )

    is_sample = uploaded is None
    is_csv_upload = uploaded is not None and uploaded.name.lower().endswith(".csv")
    separator, encoding = "Auto", "Auto"
    separator_options = {"Auto": None, "Comma": ",", "Semicolon": ";", "Tab": "\t"}

    if is_csv_upload:
        separator = st.sidebar.selectbox("CSV delimiter", list(separator_options))
        encoding = st.sidebar.selectbox(
            "CSV encoding", ["Auto", "utf-8-sig", "cp1252", "cp1256", "latin1", "utf-16"]
        )

    try:
        if is_sample:
            content = DEMO_DATA.read_bytes()
            source_name = DEMO_DATA.name
            st.info(
                "Exploring fictional sales data. Filter by region to see how profit changes, "
                "or upload a CSV or Excel file in the sidebar to analyze your own data."
            )
        else:
            content = uploaded.getvalue()
            source_name = uploaded.name

        file_key = sha256(
            content
        ).hexdigest()[:20]

        if source_name.lower().endswith(".xlsx"):

            with pd.ExcelFile(
                BytesIO(content),
                engine="openpyxl"
            ) as workbook:

                sheet_names = workbook.sheet_names

            selected_sheet = st.sidebar.selectbox(
                "Excel worksheet",
                sheet_names,
                key=f"{file_key}_sheet"
            )

            original = read_excel(
                content,
                selected_sheet
            )

            source_config = (
                f"{file_key}_{selected_sheet}"
            )

        else:

            original, used_encoding = read_csv(
                content,
                separator_options[separator],
                encoding
            )

            st.sidebar.caption(
                f"Encoding: {used_encoding}"
            )

            source_config = (
                f"{file_key}_{separator}_{encoding}"
            )

        raw_data = normalize_data(original)

    except Exception as error:

        st.error(
            f"Unable to load data: {error}"
        )

        st.stop()

    dataset_key = sha256(
        source_config.encode()
    ).hexdigest()[:20]

    st.sidebar.success(
        f"Loaded: {source_name}"
    )

    if raw_data.empty:

        st.warning(
            "The dataset contains no records."
        )

        st.stop()

    st.caption(
        f"Dataset: {source_name} | "
        f"{len(raw_data):,} rows | "
        f"{len(raw_data.columns)} columns"
    )

    if len(raw_data.columns) == 1:

        st.warning(
            "Only one column was detected. "
            "Check the CSV delimiter."
        )

    date_format = st.sidebar.selectbox(
        "Date format",
        [
            "%m/%d/%Y",
            "%d/%m/%Y"
        ],
        format_func=lambda value: (
            "MM/DD/YYYY"
            if value == "%m/%d/%Y"
            else "DD/MM/YYYY"
        )
    )

    currency_options = {
        "USD": "$",
        "SAR": "SAR ",
        "EUR": "€",
        "Unspecified": ""
    }

    st.sidebar.caption(
        "Confirm date format for uploaded files; "
        "ambiguous dates are not inferred."
    )

    selected_currency = st.sidebar.selectbox(
        "Currency display",
        list(currency_options),
        index=0 if is_sample else 3,
        key=f"{dataset_key}_currency"
    )

    currency = currency_options[
        selected_currency
    ]

    st.sidebar.caption(
        "Currency label only; "
        "no exchange-rate conversion."
    )

    number_format = st.sidebar.selectbox(
        "Number format",
        ["US", "EU"],
        format_func=lambda value: (
            "1,234.56"
            if value == "US"
            else "1.234,56"
        ),
        key=f"{dataset_key}_numbers"
    )

    mapping = create_mapping(
        raw_data,
        dataset_key
    )

    remove_duplicates = st.sidebar.checkbox(
        "Remove identical normalized rows",
        value=False
    )

    working_data = (
        raw_data.drop_duplicates().copy()
        if remove_duplicates
        else raw_data.copy()
    )

    (
        overview,
        quality,
        preview,
        insights,
        ai_tab,
        report_tab
    ) = st.tabs([
        "Overview",
        "Data Quality",
        "Data Preview",
        "Business Insights",
        "AI Assistant",
        "Reports"
    ])

    with preview:

        st.subheader("Original Dataset")

        st.caption(
            "Preview: first 1,000 rows. "
            "Downloads contain available full records."
        )

        st.dataframe(
            original.head(1000),
            hide_index=True
        )

        download_csv(
            original,
            "Download Source Records (spreadsheet-safe CSV)",
            "datamind_original.csv"
        )

    with quality:

        st.subheader("Source Data Quality")

        q1, q2, q3 = st.columns(3)

        q1.metric(
            "Rows",
            f"{len(raw_data):,}"
        )

        q2.metric(
            "Missing Values",
            int(
                raw_data.isna().sum().sum()
            )
        )

        q3.metric(
            "Duplicate Rows",
            int(
                raw_data.duplicated().sum()
            )
        )

        st.dataframe(
            quality_summary(raw_data)
        )

        if remove_duplicates:

            st.info(
                f"Removed "
                f"{len(raw_data) - len(working_data):,} "
                "identical normalized records."
            )

        st.caption(
            "Source checks treat whitespace-only cells "
            "as missing. "
            "The uploaded file is not modified."
        )

    if not mapping:

        with overview:

            st.info(
                "No business columns were detected. "
                "Open Column Mapping in the sidebar "
                "to select the correct fields."
            )

        with overview:

            st.subheader("General Data Profile")

            st.dataframe(
                quality_summary(raw_data)
            )

            st.caption(
                "Business metrics require mapping. "
                "Original records remain available."
            )

        st.stop()

    if len(set(mapping.values())) != len(mapping):

        with overview:

            st.error(
                "Each source column must be mapped "
                "to only one business field."
            )

        st.stop()

    data, invalid_values = prepare_data(
        working_data,
        mapping,
        date_format,
        number_format
    )

    analysis_key = sha256(
        repr(
            (
                dataset_key,
                mapping,
                date_format,
                number_format,
                remove_duplicates
            )
        ).encode()
    ).hexdigest()[:20]

    filtered_data = apply_filters(
        data,
        analysis_key
    )

    with quality:

        st.divider()

        st.subheader("Prepared Data Quality")

        st.dataframe(
            quality_summary(data)
        )

        if invalid_values:

            st.dataframe(
                pd.DataFrame(
                    invalid_values.items(),
                    columns=[
                        "Business Field",
                        "Invalid Type Conversions"
                    ]
                ),
                hide_index=True
            )

        checks = business_quality_checks(data)

        if checks:

            st.dataframe(
                pd.DataFrame(
                    checks.items(),
                    columns=[
                        "Quality Check",
                        "Affected Rows"
                    ]
                ),
                hide_index=True
            )

        st.caption(
            "Unexpected values are flagged for review, "
            "not automatically deleted."
        )

        download_csv(
            data,
            "Download Prepared Business Data",
            "datamind_prepared.csv"
        )

    with overview:

        st.subheader("Business Performance")

        st.caption(
            f"Analyzing {len(filtered_data):,} "
            f"of {len(data):,} prepared records."
        )

        if filtered_data.empty:

            st.warning(
                "No records match the selected filters."
            )

        else:

            display_kpis(
                filtered_data,
                currency
            )

            st.divider()

            st.subheader("Data Visualization")

            st.caption(
                "Charts exclude missing group labels "
                "and invalid numeric cells; "
                "review Data Quality for coverage."
            )

            display_charts(
                filtered_data
            )

            download_csv(
                filtered_data,
                "Download Filtered Data",
                "datamind_filtered.csv"
            )

    with preview:

        st.divider()

        st.subheader(
            "Prepared Business Data (mapped fields only)"
        )

        st.dataframe(
            data.head(1000),
            hide_index=True
        )

        st.subheader("Filtered Records")

        st.dataframe(
            filtered_data.head(1000),
            hide_index=True
        )

    with insights:

        st.subheader("Business Insights")

        if filtered_data.empty:

            st.info(
                "No data available for analysis."
            )

        else:

            display_business_analysis(
                filtered_data,
                currency
            )

    with ai_tab:

        render_ai_assistant(
            filtered_data,
            currency,
            analysis_key
        )

    with report_tab:

        render_report(
            filtered_data,
            source_name,
            currency
        )


if __name__ == "__main__":
    main()
