import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Sales Insights", layout="wide")

# Streamlit runs this file from frontend/, so add the project root to import `backend`.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.analytics.summary import load_orders, run_sample_query  # noqa: E402

STATUS_COLORS = {"Completed": "#d4edda", "Pending": "#fff3cd", "Cancelled": "#f8d7da"}
PIE_COLORS = {"Completed": "#2e7d32", "Pending": "#f9a825", "Cancelled": "#c62828"}
API_URL = os.environ.get("API_URL", "http://127.0.0.1:8000")
API_KEY = os.environ.get("API_KEY", "")


def ask_api(question: str) -> dict:
    request = urllib.request.Request(
        f"{API_URL}/ask",
        data=json.dumps({"question": question}).encode(),
        headers={"Content-Type": "application/json", "X-API-Key": API_KEY},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read())


def fetch_summary() -> str:
    request = urllib.request.Request(f"{API_URL}/summary", headers={"X-API-Key": API_KEY})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read())["summary"]


@st.cache_data
def load(query_id: str):
    return run_sample_query(query_id)


@st.cache_data
def orders_table() -> pd.DataFrame:
    return load_orders()


def summarize(df: pd.DataFrame, by: str) -> pd.DataFrame:
    done = df["status"].eq("Completed")
    return (
        df.assign(is_done=done, done_revenue=df["revenue"].where(done, 0))
        .groupby(by, as_index=False)
        .agg(
            orders=("order_id", "count"),
            completed_orders=("is_done", "sum"),
            completed_revenue=("done_revenue", "sum"),
        )
        .assign(completion_rate=lambda t: t["completed_orders"] / t["orders"])
    )


def ranked_bar(df: pd.DataFrame, category: str, title: str) -> None:
    total = df["completed_revenue"].sum()
    chart_df = df.assign(share=df["completed_revenue"] / total)
    chart = (
        alt.Chart(chart_df)
        .mark_bar()
        .encode(
            x=alt.X("completed_revenue:Q", title="Completed revenue"),
            y=alt.Y(f"{category}:N", sort="-x", title=None),
            tooltip=[
                category,
                alt.Tooltip("completed_revenue:Q", title="Revenue", format=",.0f"),
                alt.Tooltip("share:Q", title="Share", format=".1%"),
            ],
        )
        .properties(title=title, height=220)
    )
    st.altair_chart(chart)


def apply_filters(orders: pd.DataFrame) -> pd.DataFrame:
    min_date, max_date = orders["order_date"].min().date(), orders["order_date"].max().date()

    st.sidebar.header("Filters")
    picked = st.sidebar.date_input(
        "Order date", value=(min_date, max_date), min_value=min_date, max_value=max_date
    )
    start = picked[0]
    end = picked[1] if len(picked) == 2 else max_date

    regions = sorted(orders["region"].unique())
    products = sorted(orders["product"].unique())
    reps = sorted(orders["sales_rep"].unique())
    statuses = ["Completed", "Pending", "Cancelled"]

    selected_regions = st.sidebar.multiselect("Region", regions, default=regions)
    selected_products = st.sidebar.multiselect("Product", products, default=products)
    selected_reps = st.sidebar.multiselect("Sales rep", reps, default=reps)
    selected_statuses = st.sidebar.multiselect("Status", statuses, default=statuses)

    return orders[
        orders["order_date"].dt.date.between(start, end)
        & orders["region"].isin(selected_regions)
        & orders["product"].isin(selected_products)
        & orders["sales_rep"].isin(selected_reps)
        & orders["status"].isin(selected_statuses)
    ]


def status_pie(filtered: pd.DataFrame) -> None:
    counts = filtered["status"].value_counts().rename_axis("status").reset_index(name="orders")
    counts["share"] = counts["orders"] / counts["orders"].sum()
    base = alt.Chart(counts).encode(
        theta=alt.Theta("orders:Q"),
        color=alt.Color(
            "status:N",
            scale=alt.Scale(domain=list(PIE_COLORS), range=list(PIE_COLORS.values())),
            legend=alt.Legend(title="Status"),
        ),
        tooltip=["status", "orders", alt.Tooltip("share:Q", title="Share", format=".1%")],
    )
    pie = base.mark_arc(innerRadius=60) + base.mark_text(radius=120, size=13).encode(
        text=alt.Text("share:Q", format=".0%")
    )
    st.altair_chart(pie.properties(title="Orders by status", height=260))


def render_interactive(filtered: pd.DataFrame) -> None:
    if filtered.empty:
        st.warning("No orders match the current filters.")
        return

    completed = filtered[filtered["status"] == "Completed"]
    completed_revenue = completed["revenue"].sum()
    not_completed_revenue = filtered.loc[filtered["status"] != "Completed", "revenue"].sum()
    completed_count = len(completed)
    total_count = len(filtered)

    top1, top2, top3 = st.columns(3)
    top1.metric("Total revenue", f"{completed_revenue:,.0f}", help="Completed orders only")
    top2.metric("Total orders", f"{total_count:,}")
    top3.metric("Regions", f"{filtered['region'].nunique()}")

    col2, col3, col4 = st.columns(3)
    col2.metric("Completion rate", f"{completed_count / total_count:.0%}")
    if completed_count:
        col3.metric(
            "Avg order value",
            f"{completed['revenue'].mean():,.0f}",
            help=f"Median: {completed['revenue'].median():,.0f}",
        )
    else:
        col3.metric("Avg order value", "–")
    col4.metric("Not completed revenue", f"{not_completed_revenue:,.0f}", help="Pending + cancelled orders")

    st.caption("Revenue and averages use completed orders only. Order counts include all selected statuses.")

    left, right = st.columns(2)
    with left:
        status_pie(filtered)
    with right:
        if completed.empty:
            st.info("No completed orders in the current filters, so there is no monthly revenue chart.")
        else:
            monthly = summarize(filtered.assign(month=filtered["order_date"].dt.strftime("%Y-%m")), "month")
            monthly_chart = (
                alt.Chart(monthly)
                .mark_bar()
                .encode(
                    x=alt.X("month:O", title="Month"),
                    y=alt.Y("completed_revenue:Q", title="Completed revenue"),
                    tooltip=[
                        "month",
                        alt.Tooltip("completed_revenue:Q", title="Revenue", format=",.0f"),
                        "orders",
                        "completed_orders",
                    ],
                )
                .properties(title="Monthly completed revenue", height=260)
            )
            st.altair_chart(monthly_chart)

    if not completed.empty:
        left, right = st.columns(2)
        with left:
            ranked_bar(summarize(filtered, "region"), "region", "Completed revenue by region")
        with right:
            ranked_bar(summarize(filtered, "product"), "product", "Completed revenue by product")

        st.subheader("Sales reps")
        rep_table = summarize(filtered, "sales_rep").sort_values("completed_revenue", ascending=False)
        st.dataframe(
            rep_table.style.format({"completed_revenue": "{:,.0f}", "completion_rate": "{:.0%}"}),
            hide_index=True,
        )

        st.subheader("Concentration: largest completed orders")
        largest = completed.nlargest(5, "revenue")[
            ["order_id", "order_date", "region", "sales_rep", "product", "revenue"]
        ]
        top1_share = largest["revenue"].iloc[0] / completed_revenue
        top3_share = largest["revenue"].head(3).sum() / completed_revenue
        st.caption(
            f"The largest order is {top1_share:.0%} of completed revenue; the top 3 are {top3_share:.0%}."
        )
        st.dataframe(largest, hide_index=True)

    st.subheader("Order details")
    st.dataframe(
        filtered.style.map(lambda v: f"background-color: {STATUS_COLORS.get(v, '')}", subset=["status"]),
        hide_index=True,
    )


def render_sample_queries() -> None:
    st.caption("Fixed results from data/sample_queries.json. Sidebar filters do not apply here.")
    total_revenue = load("total_completed_revenue").iloc[0, 0]
    status = load("orders_by_status")

    col1, col2 = st.columns(2)
    col1.metric("Total completed revenue", f"{total_revenue:,.0f}")
    col2.metric("Total orders", f"{int(status['orders'].sum()):,}")

    st.subheader("Orders by status")
    st.dataframe(status, hide_index=True)

    left, right = st.columns(2)
    with left:
        st.subheader("Completed revenue by region")
        st.bar_chart(load("revenue_by_region"), x="region", y="revenue")
    with right:
        st.subheader("Completed revenue by product")
        st.bar_chart(load("revenue_by_product"), x="product", y="revenue")

    st.subheader("Monthly completed revenue")
    st.line_chart(load("monthly_revenue_trend"), x="month", y="revenue")

    st.subheader("Sales rep leaderboard")
    st.dataframe(load("rep_leaderboard"), hide_index=True)


@st.dialog("✨Talk to your data with our assistant", position="right")
def chat_dialog() -> None:
    history = st.session_state.setdefault("chat_messages", [])
    chat_box = st.container(height=650,border=True)

    with st.form("chat_form", clear_on_submit=True, border=False):
        question = st.text_input("Question", placeholder="Ask about your sales")
        submitted = st.form_submit_button("Send")

    if submitted and question.strip():
        history.append({"role": "user", "content": question.strip()})
        try:
            with st.spinner("Thinking..."):
                answer = ask_api(question.strip())
            history.append({"role": "assistant", "content": answer["explanation"], "sql": answer["sql"], "rows": answer["rows"]})
        except urllib.error.HTTPError as err:
            if err.code == 422:
                message = "Please ask a question with at least 3 characters."
            else:
                message = f"The API returned an error ({err.code}). Check the API terminal for details."
            history.append({"role": "assistant", "content": message})
        except (urllib.error.URLError, TimeoutError):
            history.append({"role": "assistant", "content": f"Could not reach the API at {API_URL}. Start it on port 8000 first."})

    with chat_box:
        if not history:
            st.caption("Try: “Which region earned the most completed revenue?”")
        for message in history:
            with st.chat_message(message["role"]):
                st.write(message["content"])
                if message.get("sql"):
                    st.code(message["sql"], language="sql")
                if message.get("rows"):
                    st.dataframe(pd.DataFrame(message["rows"]), hide_index=True)


st.title("Q's Sales Insights Dashboard")

st.subheader("AI summary")
st.caption("Uses all orders, not the sidebar filters. Needs the API running on port 8000.")
summary_col, chat_col = st.columns(2)
with summary_col:
    generate_summary = st.button("✨Generate summary", icon=":material/auto_awesome:")
with chat_col:
    talk_to_data = st.button("✨Talk to your data", icon=":material/chat:")

if generate_summary:
    try:
        with st.spinner("Writing summary..."):
            st.session_state["summary"] = fetch_summary()
    except urllib.error.HTTPError as err:
        st.error(f"The API returned an error ({err.code}). Check the API terminal for details.")
    except (urllib.error.URLError, TimeoutError):
        st.error(f"Could not reach the API at {API_URL}. Start it with: uv run uvicorn backend.main:app --port 8000")
if "summary" in st.session_state:
    st.markdown(st.session_state["summary"])

filtered_orders = apply_filters(orders_table())

if talk_to_data:
    chat_dialog()

interactive_tab, sample_tab = st.tabs(["Interactive dashboard", "Sample query results"])
with interactive_tab:
    render_interactive(filtered_orders)
with sample_tab:
    render_sample_queries()
