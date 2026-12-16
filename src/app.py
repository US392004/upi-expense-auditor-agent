import asyncio
import hashlib
import os
import tempfile

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from concurrent.futures import ThreadPoolExecutor
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from src.agent.tools import categorize_csv, find_duplicates, monthly_burn
from src.agent.graph import ask_agent
from src.preprocessing.csv_processor import detect_columns, standardize_transactions
def run_async_safely(coroutine):
    """Run an async task in a separate thread with its own event loop."""
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(asyncio.run, coroutine)
        return future.result()

# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Expense Auditor | UPI & Bank Statements",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# CUSTOM STYLING
# ============================================================

st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(180deg, rgba(24, 42, 68, 0.035), transparent 280px);
    }
    [data-testid="stSidebar"] {
        border-right: 1px solid rgba(128, 128, 128, 0.20);
    }
    .main-header {
        padding: 0.3rem 0 1.2rem 0;
    }
    .eyebrow {
        color: #64748b;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        margin-bottom: 0.35rem;
    }
    .main-title {
        font-size: clamp(1.8rem, 3vw, 2.55rem);
        line-height: 1.15;
        font-weight: 800;
        letter-spacing: -0.04em;
        margin: 0;
    }
    .main-subtitle {
        color: #64748b;
        margin-top: 0.45rem;
        font-size: 1rem;
    }
    .section-kicker {
        color: #64748b;
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0.10em;
        text-transform: uppercase;
        margin-bottom: 0.15rem;
    }
    .section-title {
        font-size: 1.25rem;
        font-weight: 750;
        letter-spacing: -0.02em;
        margin-bottom: 0.7rem;
    }
    .soft-card {
        border: 1px solid rgba(128, 128, 128, 0.20);
        border-radius: 15px;
        padding: 1rem 1.1rem;
        background: var(--secondary-background-color);
        min-height: 112px;
    }
    .soft-card-label {
        color: #64748b;
        font-size: 0.82rem;
        font-weight: 600;
        margin-bottom: 0.35rem;
    }
    .soft-card-value {
        font-size: clamp(1.25rem, 2vw, 1.75rem);
        line-height: 1.2;
        font-weight: 800;
        letter-spacing: -0.035em;
        overflow-wrap: anywhere;
    }
    .soft-card-help {
        color: #64748b;
        font-size: 0.76rem;
        margin-top: 0.35rem;
    }
    .info-panel {
        border: 1px solid rgba(128, 128, 128, 0.22);
        border-radius: 13px;
        padding: 0.9rem 1rem;
        background: var(--secondary-background-color);
    }
    .small-muted {
        color: #64748b;
        font-size: 0.84rem;
    }
    div[data-testid="stMetric"] {
        border: 1px solid rgba(128, 128, 128, 0.18);
        border-radius: 14px;
        padding: 0.85rem 1rem;
        background: var(--secondary-background-color);
    }
    div[data-testid="stMetricLabel"] {
        font-weight: 600;
    }
    .stButton > button {
        border-radius: 10px;
        font-weight: 650;
        min-height: 2.7rem;
    }
    .stDownloadButton > button {
        border-radius: 10px;
        font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# SESSION STATE
# ============================================================

if "audit_report" not in st.session_state:
    st.session_state.audit_report = None

if "upload_signature" not in st.session_state:
    st.session_state.upload_signature = None


# ============================================================
# HELPERS
# ============================================================

def money(value):
    """Format a numeric amount using Indian Rupee notation."""
    try:
        return f"₹{float(value):,.2f}"
    except (TypeError, ValueError):
        return "₹0.00"


def section_heading(kicker, title, description=None):
    st.markdown(
        f"""
        <div class="section-kicker">{kicker}</div>
        <div class="section-title">{title}</div>
        """,
        unsafe_allow_html=True,
    )
    if description:
        st.caption(description)


def metric_card(label, value, help_text=""):
    st.markdown(
        f"""
        <div class="soft-card">
            <div class="soft-card-label">{label}</div>
            <div class="soft-card-value">{value}</div>
            <div class="soft-card-help">{help_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def select_column(label, mapping_key, detected_mapping, columns):
    detected_column = detected_mapping.get(mapping_key)
    options = ["-- Not available --"] + list(columns)

    default_index = (
        options.index(detected_column)
        if detected_column in columns
        else 0
    )

    selected = st.selectbox(
        label,
        options,
        index=default_index,
        key=f"mapping_{mapping_key}",
    )

    return None if selected == "-- Not available --" else selected


def make_plotly_theme(fig):
    fig.update_layout(
        template="plotly",
        margin=dict(l=12, r=12, t=55, b=12),
        title=dict(font=dict(size=16)),
        legend_title_text="",
        font=dict(size=12),
    )
    return fig


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    st.markdown("## 💳 Expense Auditor")
    st.caption("UPI & Bank Statement Analyzer")
    st.divider()

    st.markdown("### 📁 Your statement")
    uploaded_file = st.file_uploader(
        "Upload a bank or UPI CSV",
        type=["csv"],
        help="Your CSV is processed locally by this application.",
    )

    st.divider()
    st.markdown("### What you can do")
    st.markdown(
        """
        - Review income and expenses
        - Explore category-wise spending
        - Track monthly cash flow
        - Review repeated transaction patterns
        - Generate an AI audit report
        """
    )

    st.divider()
    st.caption("Local CSV processing • Pandas • LangGraph • MCP")


# ============================================================
# HEADER
# ============================================================

st.markdown(
    """
    <div class="main-header">
        <div class="eyebrow">Personal finance intelligence</div>
        <div class="main-title">UPI & Bank Statement Auditor</div>
        <div class="main-subtitle">
            Understand your spending, track cash flow and review unusual
            transaction patterns from one simple dashboard.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# EMPTY STATE
# ============================================================

if uploaded_file is None:
    st.markdown(
        """
        <div class="info-panel">
            <h3 style="margin-top:0">Start with your bank statement</h3>
            <p style="color:#64748b;margin-bottom:0">
                Upload a CSV file using the sidebar. The dashboard will
                detect the columns, standardize transactions and prepare
                your financial overview.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    section_heading("Dashboard features", "Everything in one place")

    feature_cols = st.columns(3)
    features = [
        ("📊", "Financial overview", "Income, expenses and net cash flow."),
        ("📈", "Spending insights", "Category and monthly trend charts."),
        ("🔎", "Pattern review", "Review repeated transaction patterns."),
        ("📄", "Transaction history", "Filter and inspect standardized rows."),
        ("🤖", "AI financial audit", "Generate a structured audit report."),
        ("⬇️", "Export data", "Download standardized transactions."),
    ]

    for index, (emoji, title, description) in enumerate(features):
        with feature_cols[index % 3]:
            st.markdown(
                f"""
                <div class="soft-card" style="margin-bottom:0.8rem">
                    <div style="font-size:1.5rem">{emoji}</div>
                    <div style="font-weight:750;margin:0.35rem 0">{title}</div>
                    <div class="small-muted">{description}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.stop()


# ============================================================
# PROCESS UPLOADED CSV
# ============================================================

original_path = None
processed_path = None

try:
    file_bytes = uploaded_file.getvalue()
    upload_signature = hashlib.sha256(file_bytes).hexdigest()

    if st.session_state.upload_signature != upload_signature:
        st.session_state.audit_report = None
        st.session_state.upload_signature = upload_signature

    with tempfile.NamedTemporaryFile(
        delete=False,
        suffix=".csv",
    ) as temp_file:
        temp_file.write(file_bytes)
        original_path = temp_file.name

    # Read as text to preserve reference numbers and leading zeros.
    uploaded_df = pd.read_csv(
        original_path,
        encoding="utf-8-sig",
        dtype=str,
    )
    uploaded_df.columns = uploaded_df.columns.astype(str).str.strip()

    if uploaded_df.empty:
        st.error("The uploaded CSV does not contain any rows.")
        st.stop()

    st.success(f"Uploaded: **{uploaded_file.name}**")

    # --------------------------------------------------------
    # COLUMN DETECTION AND MAPPING
    # --------------------------------------------------------

    detected_mapping = detect_columns(uploaded_df) or {}

    with st.expander("⚙️ Review statement columns", expanded=False):
        st.markdown("Check the automatically detected columns. You can change them if needed.")

        if detected_mapping:
            st.json(detected_mapping)
        else:
            st.warning("Automatic column detection did not identify all required columns.")

        separate_columns_detected = bool(
            detected_mapping.get("debit_amount")
            and detected_mapping.get("credit_amount")
        )

        transaction_mode = st.radio(
            "How are amounts represented in this statement?",
            [
                "Single Amount and Debit/Credit column",
                "Separate Withdrawal and Deposit columns",
            ],
            index=1 if separate_columns_detected else 0,
            horizontal=True,
        )

        columns = list(uploaded_df.columns)
        left, right = st.columns(2)

        with left:
            transaction_id_col = select_column(
                "Transaction ID",
                "transaction_id",
                detected_mapping,
                columns,
            )
            date_col = select_column(
                "Transaction Date",
                "date",
                detected_mapping,
                columns,
            )
            description_col = select_column(
                "Description / Category",
                "description",
                detected_mapping,
                columns,
            )

        with right:
            reference_col = select_column(
                "Reference / UTR Number",
                "reference",
                detected_mapping,
                columns,
            )

            if transaction_mode.startswith("Single"):
                amount_col = select_column(
                    "Transaction Amount",
                    "amount",
                    detected_mapping,
                    columns,
                )
                type_col = select_column(
                    "Transaction Type (Dr/Cr)",
                    "type",
                    detected_mapping,
                    columns,
                )
                debit_col = None
                credit_col = None
            else:
                debit_col = select_column(
                    "Withdrawal / Debit Amount",
                    "debit_amount",
                    detected_mapping,
                    columns,
                )
                credit_col = select_column(
                    "Deposit / Credit Amount",
                    "credit_amount",
                    detected_mapping,
                    columns,
                )
                amount_col = None
                type_col = None

    # --------------------------------------------------------
    # BUILD MAPPING
    # --------------------------------------------------------

    column_mapping = {
        "date": date_col,
        "description": description_col,
    }

    if transaction_id_col:
        column_mapping["transaction_id"] = transaction_id_col

    if reference_col:
        column_mapping["reference"] = reference_col

    if transaction_mode.startswith("Single"):
        if not amount_col or not type_col:
            st.error("Select both the transaction amount and transaction type columns.")
            st.stop()

        column_mapping["amount"] = amount_col
        column_mapping["type"] = type_col
    else:
        if not debit_col or not credit_col:
            st.error("Select both the withdrawal and deposit columns.")
            st.stop()

        column_mapping["debit_amount"] = debit_col
        column_mapping["credit_amount"] = credit_col

    if not date_col or not description_col:
        st.error("Select both a transaction date and a description/category column.")
        st.stop()

    # --------------------------------------------------------
    # STANDARDIZE TRANSACTIONS
    # --------------------------------------------------------

    standardized_df = standardize_transactions(
        uploaded_df,
        column_mapping,
    )

    if standardized_df.empty:
        st.error("No valid transactions were found in this statement.")
        st.stop()

    with tempfile.NamedTemporaryFile(
        mode="w",
        delete=False,
        suffix=".csv",
        newline="",
        encoding="utf-8",
    ) as temp_file:
        standardized_df.to_csv(temp_file.name, index=False)
        processed_path = temp_file.name

    # --------------------------------------------------------
    # RUN DETERMINISTIC FINANCIAL ANALYSIS
    # --------------------------------------------------------

    analysis = categorize_csv(processed_path)
    duplicate_data = find_duplicates(processed_path)
    burn_data = monthly_burn(processed_path)

    total_transactions = len(standardized_df)
    total_expenses = float(analysis["total_expenses"])
    total_income = float(analysis["total_income"])
    net_cash_flow = total_income - total_expenses
    category_totals = analysis["category_totals"]

    # Repeated patterns are not confirmed duplicates. Support both the
    # current detailed result and older versions of find_duplicates().
    repeated_pattern_rows = int(
        duplicate_data.get("exact_match_rows", duplicate_data.get("count", 0))
    )
    possible_match_rows = int(duplicate_data.get("possible_match_rows", 0))
    pattern_records = duplicate_data.get("duplicates", [])

    # ========================================================
    # DASHBOARD SUMMARY
    # ========================================================

    st.divider()
    section_heading(
        "Your money at a glance",
        "Financial overview",
        f"{total_transactions:,} transactions successfully standardized.",
    )

    metric_cols = st.columns(4)
    with metric_cols[0]:
        metric_card("Total expenses", money(total_expenses), "All debit transactions")
    with metric_cols[1]:
        metric_card("Total income", money(total_income), "All credit transactions")
    with metric_cols[2]:
        metric_card(
            "Net cash flow",
            money(net_cash_flow),
            "Income minus expenses",
        )
    with metric_cols[3]:
        metric_card(
            "Repeated patterns",
            f"{repeated_pattern_rows:,}",
            "Rows requiring manual review",
        )

    if net_cash_flow < 0:
        st.warning(
            "Your total expenses are higher than your total income "
            "for the statement period."
        )
    else:
        st.info(
            "Your total income is higher than your total expenses "
            "for the statement period."
        )

    # ========================================================
    # TABS
    # ========================================================

    overview_tab, transactions_tab, patterns_tab, audit_tab = st.tabs(
        [
            "📊 Overview",
            "📄 Transactions",
            "🔎 Pattern review",
            "🤖 AI audit",
        ]
    )

    # --------------------------------------------------------
    # OVERVIEW TAB
    # --------------------------------------------------------

    with overview_tab:
        section_heading(
            "Spending insights",
            "Where your money goes",
            "Explore category totals and compare monthly income with expenses.",
        )

        chart_left, chart_right = st.columns(2)

        with chart_left:
            if category_totals:
                category_df = pd.DataFrame(
                    [
                        {"Category": category, "Amount": float(amount)}
                        for category, amount in category_totals.items()
                    ]
                ).sort_values("Amount", ascending=False)

                pie_fig = px.pie(
                    category_df,
                    names="Category",
                    values="Amount",
                    hole=0.58,
                    title="Expenses by category",
                )
                pie_fig.update_traces(
                    textposition="inside",
                    textinfo="percent+label",
                    hovertemplate="%{label}<br>₹%{value:,.2f}<extra></extra>",
                )
                make_plotly_theme(pie_fig)
                st.plotly_chart(pie_fig, use_container_width=True)

                st.dataframe(
                    category_df.assign(
                        Amount=category_df["Amount"].map(money)
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("No expense category data is available.")

        with chart_right:
            monthly_df = pd.DataFrame(
                [
                    {
                        "Month": month,
                        "Expenses": float(values["expenses"]),
                        "Income": float(values["income"]),
                    }
                    for month, values in burn_data.items()
                ]
            )

            if not monthly_df.empty:
                monthly_fig = go.Figure()
                monthly_fig.add_trace(
                    go.Bar(
                        x=monthly_df["Month"],
                        y=monthly_df["Expenses"],
                        name="Expenses",
                        hovertemplate="%{x}<br>Expenses: ₹%{y:,.2f}<extra></extra>",
                    )
                )
                monthly_fig.add_trace(
                    go.Bar(
                        x=monthly_df["Month"],
                        y=monthly_df["Income"],
                        name="Income",
                        hovertemplate="%{x}<br>Income: ₹%{y:,.2f}<extra></extra>",
                    )
                )
                monthly_fig.update_layout(
                    barmode="group",
                    title="Monthly income vs expenses",
                    xaxis_title="Month",
                    yaxis_title="Amount (INR)",
                )
                make_plotly_theme(monthly_fig)
                st.plotly_chart(monthly_fig, use_container_width=True)

                monthly_display = monthly_df.copy()
                monthly_display["Net cash flow"] = (
                    monthly_display["Income"] - monthly_display["Expenses"]
                )
                for col in ["Expenses", "Income", "Net cash flow"]:
                    monthly_display[col] = monthly_display[col].map(money)

                st.dataframe(
                    monthly_display,
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("No monthly transaction data is available.")

        # ----------------------------------------------------
        # MONTHLY SPENDING TREND
        # ----------------------------------------------------

        if not monthly_df.empty:
            section_heading(
                "Cash-flow trends",
                "Monthly spending trend",
                "Compare how expenses and income change across statement months.",
            )

            trend_df = monthly_df.sort_values("Month").copy()
            trend_df["Net cash flow"] = (
                trend_df["Income"] - trend_df["Expenses"]
            )

            trend_fig = go.Figure()
            trend_fig.add_trace(
                go.Scatter(
                    x=trend_df["Month"],
                    y=trend_df["Expenses"],
                    mode="lines+markers",
                    name="Expenses",
                    line=dict(width=3),
                    hovertemplate="%{x}<br>Expenses: ₹%{y:,.2f}<extra></extra>",
                )
            )
            trend_fig.add_trace(
                go.Scatter(
                    x=trend_df["Month"],
                    y=trend_df["Income"],
                    mode="lines+markers",
                    name="Income",
                    line=dict(width=3),
                    hovertemplate="%{x}<br>Income: ₹%{y:,.2f}<extra></extra>",
                )
            )
            trend_fig.add_trace(
                go.Scatter(
                    x=trend_df["Month"],
                    y=trend_df["Net cash flow"],
                    mode="lines+markers",
                    name="Net cash flow",
                    line=dict(width=2, dash="dash"),
                    hovertemplate="%{x}<br>Net cash flow: ₹%{y:,.2f}<extra></extra>",
                )
            )
            trend_fig.update_layout(
                title="Income, expenses and net cash flow over time",
                xaxis_title="Month",
                yaxis_title="Amount (INR)",
                hovermode="x unified",
            )
            make_plotly_theme(trend_fig)
            st.plotly_chart(trend_fig, use_container_width=True)

            # ------------------------------------------------
            # OPTIONAL MONTHLY BUDGET PLANNER
            # ------------------------------------------------

            section_heading(
                "Personal planning",
                "Monthly budget tracker",
                "Enter a budget to compare it with the expenses recorded for a selected month. "
                "The budget is user-provided and is not inferred from your statement.",
            )

            budget_left, budget_right = st.columns([1, 2])

            with budget_left:
                budget_month = st.selectbox(
                    "Select month",
                    trend_df["Month"].tolist(),
                    key="budget_month",
                )
                monthly_budget = st.number_input(
                    "Planned monthly budget (₹)",
                    min_value=0.0,
                    value=30000.0,
                    step=1000.0,
                    help="Set this to your intended spending limit for the selected month.",
                    key="monthly_budget",
                )

            selected_month_row = trend_df.loc[
                trend_df["Month"] == budget_month
            ].iloc[0]
            selected_month_expenses = float(selected_month_row["Expenses"])
            budget_remaining = monthly_budget - selected_month_expenses

            with budget_right:
                budget_metric_cols = st.columns(2)
                with budget_metric_cols[0]:
                    st.metric(
                        "Selected month expenses",
                        money(selected_month_expenses),
                    )
                with budget_metric_cols[1]:
                    st.metric(
                        "Budget remaining",
                        money(budget_remaining),
                        delta=money(budget_remaining),
                        delta_color="normal",
                    )

                if monthly_budget > 0:
                    budget_usage = selected_month_expenses / monthly_budget
                    st.progress(min(max(budget_usage, 0.0), 1.0))
                    st.caption(
                        f"{budget_usage * 100:.1f}% of the monthly budget used."
                    )

                    if selected_month_expenses > monthly_budget:
                        st.warning(
                            f"Expenses exceed the selected budget by "
                            f"{money(selected_month_expenses - monthly_budget)}."
                        )
                    else:
                        st.success(
                            f"You are within the selected budget by "
                            f"{money(budget_remaining)}."
                        )
                else:
                    st.info("Enter a budget greater than ₹0 to view budget progress.")

        st.download_button(
            "⬇️ Download standardized transactions",
            data=standardized_df.to_csv(index=False).encode("utf-8"),
            file_name="standardized_transactions.csv",
            mime="text/csv",
            use_container_width=False,
        )

    # --------------------------------------------------------
    # TRANSACTIONS TAB
    # --------------------------------------------------------

    with transactions_tab:
        section_heading(
            "Statement explorer",
            "Transaction history",
            "Filter transactions to inspect a particular category, direction or date range.",
        )

        history_df = standardized_df.copy()
        history_df["date"] = pd.to_datetime(history_df["date"], errors="coerce")

        filter_cols = st.columns(3)

        with filter_cols[0]:
            available_types = sorted(
                history_df["type"].dropna().astype(str).unique().tolist()
            )
            selected_types = st.multiselect(
                "Transaction type",
                available_types,
                default=available_types,
            )

        with filter_cols[1]:
            available_categories = sorted(
                history_df["description"].fillna("Uncategorized").astype(str).unique()
            )
            selected_categories = st.multiselect(
                "Category / description",
                available_categories,
                default=available_categories,
            )

        with filter_cols[2]:
            search_text = st.text_input(
                "Search transactions",
                placeholder="Search description or reference",
            )

        filtered_df = history_df.copy()

        if selected_types:
            filtered_df = filtered_df[
                filtered_df["type"].astype(str).isin(selected_types)
            ]
        else:
            filtered_df = filtered_df.iloc[0:0]

        if selected_categories:
            filtered_df = filtered_df[
                filtered_df["description"].fillna("Uncategorized").astype(str).isin(
                    selected_categories
                )
            ]
        else:
            filtered_df = filtered_df.iloc[0:0]

        if search_text.strip():
            searchable = (
                filtered_df.astype(str)
                .apply(lambda column: column.str.contains(
                    search_text.strip(),
                    case=False,
                    na=False,
                    regex=False,
                ))
                .any(axis=1)
            )
            filtered_df = filtered_df[searchable]

        st.caption(
            f"Showing **{len(filtered_df):,}** of **{len(history_df):,}** transactions."
        )
        st.dataframe(
            filtered_df,
            use_container_width=True,
            hide_index=True,
            height=480,
        )

        st.download_button(
            "⬇️ Download filtered transactions",
            data=filtered_df.to_csv(index=False).encode("utf-8"),
            file_name="filtered_transactions.csv",
            mime="text/csv",
        )

    # --------------------------------------------------------
    # REPEATED PATTERN REVIEW TAB
    # --------------------------------------------------------

    with patterns_tab:
        section_heading(
            "Review required",
            "Repeated transaction patterns",
            "Matching transaction details can occur in legitimate repeated payments. "
            "These matches are not proof of duplicate charges or fraud.",
        )

        pattern_cols = st.columns(3)
        with pattern_cols[0]:
            metric_card(
                "Repeated-pattern rows",
                f"{repeated_pattern_rows:,}",
                "Same date, category, amount and type",
            )
        with pattern_cols[1]:
            metric_card(
                "Other possible matches",
                f"{possible_match_rows:,}",
                "Additional date/amount matches, if available",
            )
        with pattern_cols[2]:
            metric_card(
                "Reference-only matches",
                "Not counted",
                "Reference numbers are not assumed unique",
            )

        st.warning(
            "Your uploaded statement maps the Category column to the description field "
            "and does not provide merchant narration. Therefore, identical category, "
            "date and amount combinations are only repeated patterns."
        )

        if pattern_records:
            pattern_df = pd.DataFrame(pattern_records)
            st.markdown("#### Rows to review")
            st.dataframe(
                pattern_df,
                use_container_width=True,
                hide_index=True,
                height=420,
            )
            st.download_button(
                "⬇️ Download pattern review",
                data=pattern_df.to_csv(index=False).encode("utf-8"),
                file_name="repeated_transaction_patterns.csv",
                mime="text/csv",
            )
        else:
            st.success("No repeated transaction patterns were identified.")

    # --------------------------------------------------------
    # AI AUDIT TAB
    # --------------------------------------------------------

    with audit_tab:
        section_heading(
            "Agent-assisted review",
            "AI financial audit",
            "Run the LangGraph agent with the available MCP financial tools.",
        )

        st.markdown(
            """
            <div class="info-panel">
                <strong>What the agent reviews</strong>
                <ul style="margin-bottom:0.2rem">
                    <li>Total expenses and income</li>
                    <li>Potentially repeated transaction patterns</li>
                    <li>Monthly expenses and net cash flow</li>
                    <li>Category-wise spending insights</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.write("")
        st.caption(
            "The analysis uses your uploaded statement. Processing time depends "
            "on the model, device and statement size."
        )

        if st.button(
            "🚀 Run financial audit",
            type="primary",
            use_container_width=True,
            key="run_financial_audit",
        ):
            audit_question = f"""
            Perform a financial audit of the uploaded bank statement.

            Use the available MCP tools to calculate:
            1. Total expenses and total income.
            2. Potentially duplicated or repeated transaction patterns.
            3. Monthly expenses, income and net cash flow.
            4. Spending categories and notable patterns supported by the data.

            Known deterministic summary:
            - Transaction count: {total_transactions}
            - Total expenses: INR {total_expenses:.2f}
            - Total income: INR {total_income:.2f}
            - Net cash flow: INR {net_cash_flow:.2f}

            Use actual tool results to verify the figures. Do not invent numbers.
            Display all currency values in Indian Rupees (INR).
            Do not describe potential duplicates as confirmed fraud.
            The statement may contain categories instead of merchant descriptions.
            Keep the report structured, concise and accurate.
            """

            with st.spinner(
                "The financial audit agent is analyzing your statement. "
                "This may take a little time..."
            ):
                try:
                    st.session_state.audit_report = run_async_safely(ask_agent(audit_question, processed_path))
                except Exception as audit_error:
                    st.error(f"The AI audit could not be completed: {audit_error}")

        if st.session_state.audit_report:
            st.divider()
            section_heading("Audit output", "Your financial audit report")
            st.markdown(st.session_state.audit_report)

            st.download_button(
                "⬇️ Download audit report",
                data=str(st.session_state.audit_report),
                file_name="financial_audit_report.md",
                mime="text/markdown",
            )

except Exception as error:
    st.error(f"Unable to process the uploaded statement: {error}")
    st.exception(error)

finally:
    if original_path and os.path.exists(original_path):
        os.remove(original_path)

    if processed_path and os.path.exists(processed_path):
        os.remove(processed_path)

