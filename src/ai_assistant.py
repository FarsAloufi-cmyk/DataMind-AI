
from pathlib import Path
import json
import os

import pandas as pd
import streamlit as st

from dotenv import load_dotenv
from groq import Groq, APIError


PROJECT_DIR = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_DIR / ".env")

MODEL = "openai/gpt-oss-20b"

METRICS = {
    "revenue": ["Sales"],
    "profit": ["Profit"],
    "orders": ["Order ID"],
    "customers": ["Customer ID"],
    "aov": ["Sales", "Order ID"],
    "margin": ["Sales", "Profit"],
    "quantity": ["Quantity"]
}

LABELS = {
    "revenue": "Total Revenue",
    "profit": "Total Profit",
    "orders": "Total Orders",
    "customers": "Total Customers",
    "aov": "Average Order Value",
    "margin": "Profit Margin",
    "quantity": "Total Quantity"
}

DIMENSIONS = [
    "none", "Region", "Category",
    "Product Name", "Year", "Month"
]

OPERATIONS = [
    "total", "group", "top",
    "bottom", "trend", "unsupported"
]

FILTER_FIELDS = [
    "none", "Region", "Category",
    "Product Name", "Year"
]


# AI query schema

QUERY_SCHEMA = {
    "type": "object",
    "properties": {
        "operation": {
            "type": "string",
            "enum": OPERATIONS
        },
        "metric": {
            "type": "string",
            "enum": list(METRICS)
        },
        "dimension": {
            "type": "string",
            "enum": DIMENSIONS
        },
        "filter_field": {
            "type": "string",
            "enum": FILTER_FIELDS
        },
        "filter_value": {
            "type": "string"
        },
        "limit": {
            "type": "integer"
        },
        "language": {
            "type": "string",
            "enum": ["ar", "en"]
        }
    },
    "required": [
        "operation",
        "metric",
        "dimension",
        "filter_field",
        "filter_value",
        "limit",
        "language"
    ],
    "additionalProperties": False
}


# Natural language interpretation

def understand_question(question, columns):

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise RuntimeError("Groq API key is missing.")

    client = Groq(
        api_key=api_key,
        timeout=30.0,
        max_retries=1
    )

    system_prompt = """
You are the query planner for DataMind AI.

Convert Arabic or English business questions into
a structured analytical plan.

Never calculate, invent numbers, or execute code.

Supported operations:
- total: overall business metric
- group: metric grouped by a dimension
- top: highest ranked groups
- bottom: lowest ranked groups
- trend: monthly trend
- unsupported: question cannot be answered safely

Supported metrics:
- revenue: sum of Sales
- profit: sum of Profit
- orders: distinct Order ID
- customers: distinct Customer ID
- aov: revenue divided by distinct orders
- margin: profit divided by revenue
- quantity: sum of Quantity

Rules:
- Use only available columns.
- Use dimension "none" for total.
- Use dimension "Month" for trend.
- Year and Month require Order Date.
- Use limit 1 for a single best or worst group.
- Use the requested limit for ranking questions.
- Support at most one exact-match question filter.
- For no filter, use filter_field "none"
  and an empty filter_value.
- Normalize known region and category names
  to their English dataset values when possible.
- Do not ignore conditions in the question.
- Mark comparisons requiring multiple filters,
  forecasting, causal questions, unknown fields,
  or unsupported operations as unsupported.
- Choose the language used by the user.
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": json.dumps({
                    "question": question,
                    "available_columns": list(columns)
                }, ensure_ascii=False)
            }
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "analysis_plan",
                "strict": True,
                "schema": QUERY_SCHEMA
            }
        },
        max_completion_tokens=1024
    )

    return json.loads(
        response.choices[0].message.content
    )


# Verified calculations

def metric_value(data, metric, calculate_kpis):

    if metric not in METRICS:
        raise ValueError("Unsupported metric.")

    required = METRICS[metric]

    missing = [
        column for column in required
        if column not in data.columns
    ]

    if missing:
        raise ValueError(
            f"Required columns unavailable: {missing}"
        )

    if data[required].isna().any().any():
        raise ValueError(
            "Required fields contain missing or invalid "
            "values. Review Data Quality before analysis."
        )

    if metric == "quantity":
        return data["Quantity"].sum()

    return calculate_kpis(data)[metric]


def filter_question(data, field, value):

    if field == "none":
        return data.copy()

    if field not in FILTER_FIELDS:
        raise ValueError("Unsupported filter.")

    if field == "Year":

        if "Order Date" not in data:
            raise ValueError("Order Date is unavailable.")

        if not value.isdigit():
            raise ValueError("Invalid year.")

        return data[
            data["Order Date"].dt.year == int(value)
        ].copy()

    if field not in data:
        raise ValueError(f"Field unavailable: {field}")

    return data[
        data[field].astype("string")
        .str.casefold()
        .eq(value.strip().casefold())
        .fillna(False)
    ].copy()


# Execute the validated analysis plan

def execute_analysis(data, plan, calculate_kpis):

    operation = plan["operation"]
    metric = plan["metric"]
    dimension = plan["dimension"]

    if operation == "unsupported":
        raise ValueError(
            "This question is not supported yet. "
            "Try a sales, profit, orders, or ranking question."
        )

    if operation not in OPERATIONS:
        raise ValueError("Invalid operation.")

    working = filter_question(
        data,
        plan["filter_field"],
        plan["filter_value"]
    )

    if working.empty:
        raise ValueError(
            "No records match the requested analysis."
        )

    if operation == "total":

        value = metric_value(
            working, metric, calculate_kpis
        )

        return {
            "value": value,
            "table": None,
            "rows": len(working),
            "columns": METRICS[metric]
        }

    if operation == "trend":
        dimension = "Month"

    if dimension not in DIMENSIONS or dimension == "none":
        raise ValueError("Invalid analysis dimension.")

    if dimension in ["Year", "Month"]:

        if "Order Date" not in working:
            raise ValueError("Order Date is unavailable.")

        if working["Order Date"].isna().any():
            raise ValueError(
                "Order dates contain invalid or missing values."
            )

        if dimension == "Year":
            working["Year"] = working["Order Date"].dt.year

        else:
            working["Month"] = (
                working["Order Date"]
                .dt.to_period("M")
                .astype(str)
            )

    if dimension not in working:
        raise ValueError(
            f"Dimension unavailable: {dimension}"
        )

    if working[dimension].isna().any():
        raise ValueError(
            f"{dimension} contains missing values."
        )

    results = []

    for name, group in working.groupby(dimension):

        value = metric_value(
            group, metric, calculate_kpis
        )

        results.append({
            dimension: name,
            "Value": value
        })

    result = pd.DataFrame(results)

    if result.empty:
        raise ValueError("No analytical result was produced.")

    limit = max(1, min(int(plan["limit"]), 20))

    if operation == "top":

        result = (
            result.dropna(subset=["Value"])
            .nlargest(limit, "Value", keep="all")
        )

    elif operation == "bottom":

        result = (
            result.dropna(subset=["Value"])
            .nsmallest(limit, "Value", keep="all")
        )

    elif operation == "trend":

        result = result.sort_values(dimension)

    else:

        result = result.sort_values(
            "Value", ascending=False
        )

    if result.empty:
        raise ValueError(
            "The requested metric is undefined."
        )

    return {
        "value": None,
        "table": result.reset_index(drop=True),
        "rows": len(working),
        "columns": METRICS[metric]
    }


# Result formatting

def format_result(value, metric, currency):

    if value is None or pd.isna(value):
        return "N/A"

    if metric == "margin":
        return f"{value:.2f}%"

    if metric in ["revenue", "profit", "aov"]:
        return f"{currency}{value:,.2f}"

    return f"{value:,.0f}"


# Streamlit assistant

def render_ai_assistant(data, calculate_kpis, currency=""):

    st.subheader("DataMind AI Assistant")

    st.caption(
        "Ask questions in Arabic or English. "
        "All calculations are performed using Python."
    )

    st.info(
        "Examples: What is the total revenue? "
        "Which region has the highest profit? "
        "Show monthly sales trends."
    )

    st.caption(
        "The AI receives your question and available "
        "column names, not the dataset records."
    )

    if data.empty:
        st.warning("No data available for analysis.")
        return

    with st.form("ai_question_form"):

        question = st.text_input(
            "Ask about your data",
            placeholder="ما المنطقة الأكثر ربحًا؟",
            max_chars=500
        )

        submitted = st.form_submit_button(
            "Analyze",
            type="primary"
        )

    if not submitted or not question.strip():
        return

    try:

        with st.spinner("Analyzing your question..."):

            plan = understand_question(
                question,
                data.columns
            )

            result = execute_analysis(
                data,
                plan,
                calculate_kpis
            )

        metric = plan["metric"]

        st.success("Analysis completed.")

        if result["table"] is None:

            st.metric(
                LABELS[metric],
                format_result(
                    result["value"],
                    metric,
                    currency
                )
            )

        else:

            table = result["table"].copy()

            if plan["language"] == "ar":
                st.write("نتائج التحليل بناءً على بياناتك:")
            else:
                st.write("Analysis results:")

            if plan["operation"] in ["top", "bottom"]:

                first = table.iloc[0]
                group_name = str(first.iloc[0])

                st.metric(
                    group_name,
                    format_result(
                        first["Value"],
                        metric,
                        currency
                    )
                )

            if plan["operation"] == "trend":

                st.line_chart(
                    table.set_index("Month")["Value"]
                )

            table["Value"] = table["Value"].apply(
                lambda value: format_result(
                    value, metric, currency
                )
            )

            st.dataframe(
                table.rename(
                    columns={"Value": LABELS[metric]}
                ),
                hide_index=True
            )

        st.caption(
            f"Source: {', '.join(result['columns'])} | "
            f"Analyzed records: {result['rows']:,}"
        )

        with st.expander("View Analysis Plan"):
            st.json(plan)

    except APIError as error:

        if getattr(error, "status_code", None) == 429:
            st.warning(
                "Free API rate limit reached. "
                "Please try again later."
            )
        else:
            st.error(
                "Unable to connect to the AI service. "
                "Check API settings and try again."
            )

    except ValueError as error:
        st.warning(str(error))

    except Exception:
        st.error(
            "Analysis could not be completed. "
            "Check the API configuration and try again."
        )
