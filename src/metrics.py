"""Shared dashboard, assistant and report calculations."""


def calculate_kpis(data):
    """Calculate business metrics using distinct IDs and complete inputs for ratios."""

    revenue = None
    profit = None
    orders = None
    customers = None
    average_order_value = None
    profit_margin = None

    if data.empty:

        return {
            "revenue": None,
            "profit": None,
            "orders": None,
            "customers": None,
            "aov": None,
            "margin": None
        }

    if "Sales" in data and data["Sales"].notna().any():

        revenue = data["Sales"].sum(min_count=1)

    if "Profit" in data and data["Profit"].notna().any():

        profit = data["Profit"].sum(min_count=1)

    if "Order ID" in data and data["Order ID"].notna().any():

        orders = data["Order ID"].nunique()

    if "Customer ID" in data and data["Customer ID"].notna().any():

        customers = data["Customer ID"].nunique()

    if (
        revenue is not None
        and orders
        and data["Sales"].notna().all()
        and data["Order ID"].notna().all()
    ):

        average_order_value = revenue / orders

    if (
        revenue is not None
        and profit is not None
        and revenue != 0
        and data["Sales"].notna().all()
        and data["Profit"].notna().all()
    ):

        profit_margin = (
            profit / revenue
        ) * 100

    return {
        "revenue": revenue,
        "profit": profit,
        "orders": orders,
        "customers": customers,
        "aov": average_order_value,
        "margin": profit_margin
    }


def grouped_sum(data, dimension, metric):

    return (
        data.groupby(
            dimension,
            dropna=True
        )[metric]
        .sum(min_count=1)
        .dropna()
        .reset_index()
    )
