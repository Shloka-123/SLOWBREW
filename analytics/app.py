
from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
import sqlite3

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="SLOWBREW | Business Analytics",
    page_icon="☕",
    layout="wide"
)

# ---------------- STYLING ----------------
st.markdown("""
<style>
.stApp {
    background-color: #F5EBDD;
    color: #2B1712;
}
h1, h2, h3 {
    color: #2B1712;
}
[data-testid="stMetric"] {
    background: #E5D5C1;
    padding: 18px;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

# ---------------- LOAD DATA ----------------
DATA_PATH = (
    Path(__file__).resolve().parent.parent
    / "data" / "historical" / "Coffee Shop Sales.xlsx"
)

@st.cache_data
def load_data():
    df = pd.read_excel(DATA_PATH)

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"]
    )
    df["transaction_time"] = pd.to_datetime(
        df["transaction_time"].astype(str)
    )

    df["revenue"] = df["transaction_qty"] * df["unit_price"]
    df["hour"] = df["transaction_time"].dt.hour

    return df

try:
    df = load_data()
except Exception as e:
    st.error(f"Could not load dataset: {e}")
    st.stop()

# ---------------- SIDEBAR FILTERS ----------------
st.sidebar.title("Dashboard Filters")

min_date = df["transaction_date"].min().date()
max_date = df["transaction_date"].max().date()

date_range = st.sidebar.date_input(
    "Select date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

stores = sorted(df["store_location"].unique())
selected_stores = st.sidebar.multiselect(
    "Store location",
    stores,
    default=stores
)

categories = sorted(df["product_category"].unique())
selected_categories = st.sidebar.multiselect(
    "Product category",
    categories,
    default=categories
)

# ---------------- FILTER DATA ----------------
if len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

filtered = df[
    (df["transaction_date"].dt.date >= start_date) &
    (df["transaction_date"].dt.date <= end_date) &
    (df["store_location"].isin(selected_stores)) &
    (df["product_category"].isin(selected_categories))
].copy()

if filtered.empty:
    st.warning("No transactions found for these filters.")
    st.stop()

# ---------------- HEADER ----------------
st.title("SLOWBREW")
st.subheader("Business Intelligence Dashboard")
st.caption(
    "Historical coffee shop sales analysis | January–June 2023"
)

st.info(
    "Data source: Maven Coffee Shop Sales dataset. "
    "These are historical external sales, not actual SLOWBREW orders."
)

# ---------------- KPIs ----------------
revenue = filtered["revenue"].sum()
transactions = filtered["transaction_id"].nunique()
units = filtered["transaction_qty"].sum()
avg_transaction = revenue / transactions if transactions else 0

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Revenue", f"${revenue:,.2f}")
c2.metric("Transactions", f"{transactions:,}")
c3.metric("Units Sold", f"{units:,}")
c4.metric("Avg. Transaction Value", f"${avg_transaction:,.2f}")

st.divider()

# ---------------- REVENUE TREND ----------------
st.subheader("Revenue Over Time")

daily = (
    filtered.groupby("transaction_date", as_index=False)["revenue"]
    .sum()
)

fig_daily = px.line(
    daily,
    x="transaction_date",
    y="revenue",
    markers=True,
    labels={
        "transaction_date": "Date",
        "revenue": "Revenue ($)"
    }
)
fig_daily.update_traces(line_color="#6F4632")
fig_daily.update_layout(
    plot_bgcolor="#F5EBDD",
    paper_bgcolor="#F5EBDD"
)
st.plotly_chart(fig_daily, use_container_width=True)

# ---------------- CATEGORY ANALYSIS ----------------
left, right = st.columns(2)

with left:
    st.subheader("Revenue by Category")

    category_data = (
        filtered.groupby("product_category", as_index=False)["revenue"]
        .sum()
        .sort_values("revenue", ascending=False)
    )

    fig_category = px.pie(
        category_data,
        names="product_category",
        values="revenue",
        hole=0.45
    )
    st.plotly_chart(fig_category, use_container_width=True)

with right:
    st.subheader("Top 10 Products")

    top_products = (
        filtered.groupby("product_detail", as_index=False)["transaction_qty"]
        .sum()
        .nlargest(10, "transaction_qty")
        .sort_values("transaction_qty")
    )

    fig_products = px.bar(
        top_products,
        x="transaction_qty",
        y="product_detail",
        orientation="h",
        labels={
            "transaction_qty": "Units Sold",
            "product_detail": "Product"
        }
    )
    fig_products.update_traces(marker_color="#6F4632")
    st.plotly_chart(fig_products, use_container_width=True)

# ---------------- STORE PERFORMANCE ----------------
left, right = st.columns(2)

with left:
    st.subheader("Store Performance")

    store_data = (
        filtered.groupby("store_location", as_index=False)["revenue"]
        .sum()
        .sort_values("revenue", ascending=False)
    )

    fig_store = px.bar(
        store_data,
        x="store_location",
        y="revenue",
        labels={
            "store_location": "Store",
            "revenue": "Revenue ($)"
        }
    )
    fig_store.update_traces(marker_color="#C58A52")
    st.plotly_chart(fig_store, use_container_width=True)

with right:
    st.subheader("Transactions by Hour")

    hourly = (
        filtered.groupby("hour")["transaction_id"]
        .nunique()
        .reset_index(name="transactions")
    )

    fig_hour = px.bar(
        hourly,
        x="hour",
        y="transactions",
        labels={
            "hour": "Hour of Day",
            "transactions": "Transactions"
        }
    )
    fig_hour.update_traces(marker_color="#6F4632")
    st.plotly_chart(fig_hour, use_container_width=True)

# ---------------- BUSINESS INSIGHTS ----------------
st.divider()
st.header("Business Insights")

best_product = (
    filtered.groupby("product_detail")["transaction_qty"]
    .sum().idxmax()
)

best_store = (
    filtered.groupby("store_location")["revenue"]
    .sum().idxmax()
)

peak_hour = (
    filtered.groupby("hour")["transaction_id"]
    .nunique().idxmax()
)

best_category = (
    filtered.groupby("product_category")["revenue"]
    .sum().idxmax()
)

busy_day = (
    filtered.groupby(filtered["transaction_date"].dt.day_name())["transaction_id"]
    .nunique()
    .idxmax()
)

a, b = st.columns(2)

with a:
    st.success(f"🏆 Best-selling product: {best_product}")
    st.info(f"🏬 Highest-revenue store: {best_store}")
    st.info(f"☕ Best-performing category: {best_category}")

with b:
    st.success(f"⏰ Peak sales hour: {peak_hour}:00")
    st.info(f"📅 Busiest day: {busy_day}")

st.subheader("Business Recommendations")

recommendations = [
    f"Focus promotions on {best_product}, your highest-selling product.",
    f"Study the practices at {best_store}, your highest-revenue store.",
    f"Consider staffing and promotional offers around {peak_hour}:00.",
    f"Feature {best_category} more prominently in your product catalogue."
]

for recommendation in recommendations:
    st.markdown(f"- {recommendation}")

# ---------------- SALES CHANNEL COMPARISON ----------------
st.divider()
st.header("Sales Channel Overview")

cafe_revenue = revenue

# Prototype online sales data (illustrative)
online_sales = pd.DataFrame({
    "channel": ["Online Store", "Online Store", "Online Store"],
    "revenue": [1250, 1800, 950]
})

online_revenue = online_sales["revenue"].sum()

channel_data = pd.DataFrame({
    "Sales Channel": ["Café", "Online Store"],
    "Revenue": [cafe_revenue, online_revenue]
})

left, right = st.columns(2)

left.metric("Historical Café Revenue", f"${cafe_revenue:,.2f}")
right.metric("Illustrative Online Revenue", f"${online_revenue:,.2f}")

fig_channels = px.bar(
    channel_data,
    x="Sales Channel",
    y="Revenue",
    color="Sales Channel",
    title="Café vs Online Revenue"
)

st.plotly_chart(fig_channels, use_container_width=True)

st.caption(
    "Note: Online figures are illustrative prototype data, "
    "not actual SLOWBREW customer orders."
)

# ---------------- PRODUCT INSIGHTS ----------------
st.divider()
st.header("Product Performance Insights")

product_summary = (
    filtered.groupby("product_detail")
    .agg(
        units_sold=("transaction_qty", "sum"),
        revenue=("revenue", "sum"),
        transactions=("transaction_id", "nunique")
    )
    .reset_index()
    .sort_values("revenue", ascending=False)
)

top_revenue_product = product_summary.iloc[0]

p1, p2, p3 = st.columns(3)

p1.metric(
    "Top Revenue Product",
    top_revenue_product["product_detail"]
)

p2.metric(
    "Product Revenue",
    f"${top_revenue_product['revenue']:,.2f}"
)

p3.metric(
    "Units Sold",
    f"{int(top_revenue_product['units_sold']):,}"
)

st.subheader("Top Products by Revenue")

fig_revenue_products = px.bar(
    product_summary.head(10).sort_values("revenue"),
    x="revenue",
    y="product_detail",
    orientation="h",
    title="Top 10 Products by Revenue",
    labels={
        "revenue": "Revenue ($)",
        "product_detail": "Product"
    }
)

fig_revenue_products.update_traces(marker_color="#6F4632")
st.plotly_chart(fig_revenue_products, use_container_width=True)

st.subheader("Product Performance Table")
st.dataframe(product_summary, use_container_width=True)

# ---------------- DATA TABLE ----------------
st.divider()
st.subheader("Transaction Data")

with st.expander("View filtered transaction records"):
    st.dataframe(filtered, use_container_width=True)

st.caption("SLOWBREW | Good things take time.")

# ==================================================
# LIVE SLOWBREW DATABASE ANALYTICS
# ==================================================

st.divider()
st.title("Live SLOWBREW Operations")
st.caption("Real-time business data from your SLOWBREW SQLite database.")

DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "backend" / "slowbrew.db"
)

if st.button("Refresh Live Data"):
    st.rerun()

if not DB_PATH.exists():
    st.error(f"Database not found: {DB_PATH}")
else:
    try:
        with sqlite3.connect(DB_PATH) as conn:

            # Fetch orders
            live_orders = pd.read_sql_query("""
                SELECT
                    id AS order_id,
                    customer_id,
                    channel,
                    total,
                    status
                FROM orders
                ORDER BY id DESC
            """, conn)

            # Fetch products and inventory
            live_inventory = pd.read_sql_query("""
                SELECT
                    id,
                    name,
                    category,
                    price,
                    stock
                FROM products
                ORDER BY name
            """, conn)

            # Fetch customer count
            live_customers = pd.read_sql_query("""
                SELECT COUNT(*) AS customer_count
                FROM customers
            """, conn)

            # Fetch product sales
            live_product_sales = pd.read_sql_query("""
                SELECT
                    p.name AS product,
                    p.category,
                    SUM(oi.quantity) AS units_sold,
                    SUM(oi.quantity * oi.price) AS revenue
                FROM order_items oi
                JOIN products p ON oi.product_id = p.id
                JOIN orders o ON oi.order_id = o.id
                GROUP BY p.id, p.name, p.category
                ORDER BY revenue DESC
            """, conn)

            # Fetch revenue by sales channel
            live_channels = pd.read_sql_query("""
                SELECT
                    channel,
                    COUNT(*) AS total_orders,
                    SUM(total) AS revenue
                FROM orders
                GROUP BY channel
            """, conn)

            # Fetch recent orders with customer names
            recent_orders = pd.read_sql_query("""
                SELECT
                    o.id AS order_id,
                    c.name AS customer,
                    o.channel,
                    o.total,
                    o.status
                FROM orders o
                LEFT JOIN customers c
                    ON o.customer_id = c.id
                ORDER BY o.id DESC
                LIMIT 20
            """, conn)

        # Calculate live KPIs
        total_live_orders = len(live_orders)
        total_live_revenue = live_orders["total"].sum()
        customer_count = int(
            live_customers["customer_count"].iloc[0]
        )
        average_order = (
            total_live_revenue / total_live_orders
            if total_live_orders else 0
        )

        # LIVE KPIs
        st.subheader("Business Overview")

        k1, k2, k3, k4 = st.columns(4)

        k1.metric("Actual Orders", f"{total_live_orders:,}")
        k2.metric("Actual Revenue", f"${total_live_revenue:,.2f}")
        k3.metric("Registered Customers", f"{customer_count:,}")
        k4.metric("Average Order Value", f"${average_order:,.2f}")

        # SALES CHANNELS
        st.divider()
        st.subheader("Actual Sales by Channel")

        if not live_channels.empty:
            channel_chart = px.bar(
                live_channels,
                x="channel",
                y="revenue",
                color="channel",
                text_auto=".2f",
                title="SLOWBREW Revenue by Channel",
                labels={
                    "channel": "Sales Channel",
                    "revenue": "Revenue ($)"
                }
            )
            st.plotly_chart(
                channel_chart,
                use_container_width=True
            )
        else:
            st.info("No actual orders recorded yet.")

        # PRODUCT PERFORMANCE
        st.divider()
        st.subheader("Actual Product Performance")

        if not live_product_sales.empty:
            product_chart = px.bar(
                live_product_sales,
                x="product",
                y="revenue",
                color="category",
                title="Revenue by SLOWBREW Product",
                labels={
                    "product": "Product",
                    "revenue": "Revenue ($)"
                }
            )
            st.plotly_chart(
                product_chart,
                use_container_width=True
            )

            st.dataframe(
                live_product_sales,
                use_container_width=True
            )
        else:
            st.info("Product sales will appear after orders are placed.")

        # INVENTORY
        st.divider()
        st.subheader("Live Inventory Management")

        inventory_value = (
            live_inventory["price"] * live_inventory["stock"]
        ).sum()

        i1, i2 = st.columns(2)
        i1.metric(
            "Total Units in Stock",
            f"{live_inventory['stock'].sum():,}"
        )
        i2.metric(
            "Inventory Retail Value",
            f"${inventory_value:,.2f}"
        )

        st.dataframe(
            live_inventory,
            use_container_width=True
        )

        low_stock = live_inventory[
            live_inventory["stock"] <= 10
        ]

        if not low_stock.empty:
            st.warning("Some products have low stock!")
            st.dataframe(low_stock, use_container_width=True)
        else:
            st.success("All products have more than 10 units in stock.")

        # RECENT ORDERS
        st.divider()
        st.subheader("Recent Customer Orders")

        if not recent_orders.empty:
            st.dataframe(
                recent_orders,
                use_container_width=True
            )
        else:
            st.info("No customer orders recorded yet.")

    except Exception as e:
        st.error(f"Could not load live database analytics: {e}")

st.caption("SLOWBREW | Live Business Intelligence")
