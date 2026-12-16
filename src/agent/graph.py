
import asyncio
import json
import sys
import time
from pathlib import Path
from typing import TypedDict

from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.graph import StateGraph, START, END


class AuditState(TypedDict, total=False):
    file_path: str
    expense_data: dict
    duplicate_data: dict
    monthly_data: dict


def format_inr(amount):
    """Format a number as Indian Rupees."""

    amount = float(amount)

    if amount < 0:
        return f"-₹{abs(amount):,.2f}"

    return f"₹{amount:,.2f}"


def parse_mcp_result(result):
    """Convert MCP text responses into Python dictionaries."""

    if isinstance(result, dict):
        return result

    if isinstance(result, list):
        for item in result:
            if isinstance(item, dict):
                if item.get("type") == "text":
                    text_data = item.get("text", "")

                    try:
                        parsed = json.loads(text_data)

                        if isinstance(parsed, dict):
                            return parsed

                        raise TypeError(
                            "MCP JSON response is not a dictionary."
                        )

                    except json.JSONDecodeError as error:
                        raise ValueError(
                            f"Could not parse MCP response: {text_data}"
                        ) from error

    raise TypeError(
        f"Unexpected MCP response format: {type(result)}"
    )


def create_verified_report(
    expense_data,
    duplicate_data,
    monthly_data,
):
    """Build a report using verified MCP tool results."""

    total_expenses = expense_data["total_expenses"]
    total_income = expense_data["total_income"]
    net_cash_flow = total_income - total_expenses

    lines = [
        "# Your Financial Audit Report",
        "",
        "## Financial Overview",
        "",
        f"- **Total Transactions:** "
        f"{expense_data['transaction_count']:,}",
        f"- **Total Expenses:** {format_inr(total_expenses)}",
        f"- **Total Income:** {format_inr(total_income)}",
        f"- **Net Cash Flow:** {format_inr(net_cash_flow)}",
        "",
        "## Expense Categories",
        "",
    ]

    for category, amount in expense_data["category_totals"].items():
        lines.append(
            f"- **{category}:** {format_inr(amount)}"
        )

    lines.extend([
        "",
        "## Repeated Transaction Patterns",
        "",
        f"- **Rows flagged for review:** {duplicate_data['count']}",
        f"- **Exact detail match rows:** "
        f"{duplicate_data['exact_match_rows']}",
        f"- **Possible amount/date match rows:** "
        f"{duplicate_data['possible_match_rows']}",
        "",
        duplicate_data["warning"],
        "",
        "These patterns require manual review. "
        "They are not proof of fraud.",
        "",
        "## Monthly Financial Summary",
        "",
        "| Month | Expenses | Income | Net Cash Flow |",
        "|---|---:|---:|---:|",
    ])

    for month, values in sorted(monthly_data.items()):
        lines.append(
            f"| {month} "
            f"| {format_inr(values['expenses'])} "
            f"| {format_inr(values['income'])} "
            f"| {format_inr(values['net_cash_flow'])} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "*Financial values are calculated using Pandas through MCP tools. "
        "LangGraph orchestrates the audit workflow.*",
    ])

    return "\n".join(lines)


async def build_audit_graph(tools):
    """Create a LangGraph workflow for concurrent MCP execution."""

    tool_map = {
        tool.name: tool
        for tool in tools
    }

    required_tools = [
        "analyze_expenses",
        "detect_duplicates",
        "calculate_monthly_burn",
    ]

    missing_tools = [
        name for name in required_tools
        if name not in tool_map
    ]

    if missing_tools:
        raise RuntimeError(
            f"Missing MCP tools: {missing_tools}"
        )

    async def run_mcp_tools(state: AuditState):
        """Execute all three MCP tools concurrently."""

        file_path = state["file_path"]

        print(
            "[LangGraph] Running three MCP tools concurrently...",
            flush=True,
        )

        start = time.time()

        expense_task = tool_map["analyze_expenses"].ainvoke(
            {"file_path": file_path}
        )

        duplicate_task = tool_map["detect_duplicates"].ainvoke(
            {"file_path": file_path}
        )

        monthly_task = tool_map["calculate_monthly_burn"].ainvoke(
            {"file_path": file_path}
        )

        expense_data, duplicate_data, monthly_data = await asyncio.gather(
            expense_task,
            duplicate_task,
            monthly_task,
        )

        elapsed = time.time() - start

        print(
            f"[LangGraph] All MCP tools completed in "
            f"{elapsed:.2f} seconds.",
            flush=True,
        )

        return {
            "expense_data": expense_data,
            "duplicate_data": duplicate_data,
            "monthly_data": monthly_data,
        }

    workflow = StateGraph(AuditState)

    workflow.add_node("run_mcp_tools", run_mcp_tools)

    workflow.add_edge(START, "run_mcp_tools")
    workflow.add_edge("run_mcp_tools", END)

    return workflow.compile()


async def ask_agent(question: str, file_path: str):
    """Execute the LangGraph + MCP financial audit."""

    start_time = time.time()

    print("[1/3] Connecting to MCP server...", flush=True)

    client = MultiServerMCPClient(
        {
            "expense_tools": {
                "command": sys.executable,
                "args": ["-m", "src.agent.mcp_server"],
                "transport": "stdio",
            }
        }
    )

    tools = await client.get_tools()

    print(
        f"[2/3] MCP connected. Available tools: {len(tools)}",
        flush=True,
    )

    graph = await build_audit_graph(tools)

    print("[3/3] Starting LangGraph audit...", flush=True)

    result = await graph.ainvoke(
        {
            "file_path": file_path,
        },
        config={
            "recursion_limit": 6,
        },
    )

    # Convert MCP responses into Python dictionaries.
    expense_data = parse_mcp_result(result["expense_data"])
    duplicate_data = parse_mcp_result(result["duplicate_data"])
    monthly_data = parse_mcp_result(result["monthly_data"])

    # Generate the report using converted data only.
    report = create_verified_report(
        expense_data,
        duplicate_data,
        monthly_data,
    )

    elapsed = time.time() - start_time

    print(
        f"Audit completed in {elapsed:.2f} seconds.",
        flush=True,
    )

    return report


async def main():

    project_root = Path(__file__).resolve().parents[2]

    sample_file = (
        project_root
        / "data"
        / "sample_transactions.csv"
    )

    question = (
        "Audit expenses, income, repeated transaction patterns, "
        "and monthly cash flow."
    )

    print("Starting Expense Auditor...", flush=True)

    answer = await ask_agent(
        question,
        str(sample_file),
    )

    print("\n===== VERIFIED AUDIT REPORT =====")
    print(answer)


if __name__ == "__main__":
    asyncio.run(main())
