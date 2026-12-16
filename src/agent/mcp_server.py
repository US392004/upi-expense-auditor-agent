
from mcp.server.fastmcp import FastMCP

from src.agent.tools import (
    categorize_csv,
    find_duplicates,
    monthly_burn,
)

mcp = FastMCP("UPI Expense Auditor")


@mcp.tool()
def analyze_expenses(file_path: str) -> dict:
    """Calculate verified expense, income and category summaries."""

    result = categorize_csv(file_path)

    # Do not send all transaction records to the LLM.
    return {
        "transaction_count": len(result["transactions"]),
        "total_expenses": result["total_expenses"],
        "total_income": result["total_income"],
        "category_totals": result["category_totals"],
    }


@mcp.tool()
def detect_duplicates(file_path: str) -> dict:
    """Identify repeated transaction patterns for manual review."""

    result = find_duplicates(file_path)

    # Return summary counts instead of hundreds of transaction rows.
    return {
        "count": result["count"],
        "exact_match_rows": result["exact_match_rows"],
        "possible_match_rows": result["possible_match_rows"],
        "warning": result["warning"],
    }


@mcp.tool()
def calculate_monthly_burn(file_path: str) -> dict:
    """Calculate monthly expenses, income and net cash flow."""

    return monthly_burn(file_path)


if __name__ == "__main__":
    mcp.run()
