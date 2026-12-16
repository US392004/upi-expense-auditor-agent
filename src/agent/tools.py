
import pandas as pd
from pathlib import Path


# Category keywords
CATEGORY_RULES = {
    "Food": ["zomato", "swiggy", "restaurant", "food", "cafe"],
    "Shopping": ["amazon", "flipkart", "shopping", "myntra"],
    "Transportation": ["uber", "ola", "petrol", "fuel", "metro"],
    "Utilities": ["electricity", "water bill", "gas bill", "internet"],
    "Healthcare": ["medical", "pharmacy", "hospital", "doctor"],
    "Entertainment": ["netflix", "spotify", "movie", "cinema"],
    "Income": ["salary", "freelance", "income"],
}


def load_transactions(file_path):
    """Load and validate transaction CSV."""

    df = pd.read_csv(file_path)

    required_columns = {
        "transaction_id",
        "date",
        "description",
        "amount",
        "type",
        "reference",
    }

    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    df["date"] = pd.to_datetime(
        df["date"], errors="coerce"
    )

    df["amount"] = pd.to_numeric(
        df["amount"], errors="coerce"
    )

    df["type"] = df["type"].astype(str).str.upper()

    if df["date"].isna().any():
        raise ValueError("Invalid transaction dates found.")

    if df["amount"].isna().any():
        raise ValueError("Invalid transaction amounts found.")

    if (df["amount"] < 0).any():
        raise ValueError(
            "Amounts must be non-negative. "
            "Use type DEBIT or CREDIT to indicate direction."
        )

    if not df["type"].isin(["DEBIT", "CREDIT"]).all():
        raise ValueError("Transaction type must be DEBIT or CREDIT.")

    return df


def categorize_transaction(description):
    """Categorize transaction using merchant keywords."""

    description = str(description).lower()

    for category, keywords in CATEGORY_RULES.items():
        if any(keyword in description for keyword in keywords):
            return category

    return "Other"


def categorize_csv(file_path):
    """Categorize transactions and return spending totals."""

    df = load_transactions(file_path)

    df["category"] = df["description"].apply(
        categorize_transaction
    )

    expenses = df[df["type"] == "DEBIT"].copy()

    category_totals = (
        expenses.groupby("category")["amount"]
        .sum()
        .sort_values(ascending=False)
    )

    return {
        "transactions": df.to_dict(orient="records"),
        "category_totals": category_totals.to_dict(),
        "total_expenses": float(expenses["amount"].sum()),
        "total_income": float(
            df.loc[df["type"] == "CREDIT", "amount"].sum()
        ),
    }


def find_duplicates(file_path):
    """Identify potential duplicate transactions using transaction details."""

    df = load_transactions(file_path)

    # Normalize category/description values.
    df["_description"] = (
        df["description"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.lower()
    )

    # Level 1: Same date, description, amount and transaction type.
    exact_mask = df.duplicated(
        subset=[
            "date",
            "_description",
            "amount",
            "type"
        ],
        keep=False
    )

    exact_matches = df.loc[exact_mask].copy()

    # Level 2: Same date, amount and type, but different description.
    possible_mask = df.duplicated(
        subset=[
            "date",
            "amount",
            "type"
        ],
        keep=False
    )

    possible_matches = df.loc[possible_mask].copy()
    possible_matches = possible_matches[
        ~possible_matches["transaction_id"].isin(
            exact_matches["transaction_id"]
        )
    ]

    exact_matches["match_type"] = "Exact transaction details"
    possible_matches["match_type"] = "Possible amount/date match"

    combined = pd.concat(
        [exact_matches, possible_matches],
        ignore_index=True
    )

    combined = combined.drop(
        columns=["_description"],
        errors="ignore"
    )

    return {
        "count": int(len(combined)),
        "exact_match_rows": int(len(exact_matches)),
        "possible_match_rows": int(len(possible_matches)),
        "duplicates": combined.to_dict(orient="records"),
        "warning": (
            "These are potential duplicate transactions, not confirmed fraud. "
            "The statement's reference numbers are not treated as unique IDs."
        )
    }


def monthly_burn(file_path):
    """Calculate expenses, income and net cash flow by month."""

    df = load_transactions(file_path)

    df["month"] = df["date"].dt.to_period("M").astype(str)

    expenses = df[df["type"] == "DEBIT"]
    income = df[df["type"] == "CREDIT"]

    expense_totals = expenses.groupby("month")["amount"].sum()
    income_totals = income.groupby("month")["amount"].sum()

    months = sorted(set(expense_totals.index) | set(income_totals.index))

    result = {}

    for month in months:
        expense = float(expense_totals.get(month, 0))
        earnings = float(income_totals.get(month, 0))

        result[month] = {
            "expenses": expense,
            "income": earnings,
            "net_cash_flow": earnings - expense,
        }

    return result
