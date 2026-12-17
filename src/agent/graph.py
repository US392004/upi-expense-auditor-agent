import asyncio
import json
import os
import sys
import time
import uuid
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
from langchain_core.runnables import RunnableConfig
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.graph import StateGraph, START, END
from langfuse import get_client
from langfuse.langchain import CallbackHandler

# Load local environment variables before initializing Langfuse.
load_dotenv()


class AuditState(TypedDict, total=False):
    file_path: str
    filesystem_verified: bool
    expense_data: dict
    duplicate_data: dict
    monthly_data: dict


def create_langfuse_tracing():
    """
    Create Langfuse client and LangChain callback handler when credentials
    are configured. Return (None, None) when tracing is not configured.
    """
    public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
    secret_key = os.getenv("LANGFUSE_SECRET_KEY")

    if not public_key or not secret_key:
        print(
            "[Langfuse] Tracing disabled: credentials are not configured.",
            flush=True,
        )
        return None, None

    # Langfuse Python SDK v5 reads LANGFUSE_BASE_URL.
    # Keep compatibility with this project's existing LANGFUSE_HOST setting.
    if not os.getenv("LANGFUSE_BASE_URL"):
        existing_host = os.getenv("LANGFUSE_HOST")
        if existing_host:
            os.environ["LANGFUSE_BASE_URL"] = existing_host

    client = get_client()
    callback_handler = CallbackHandler()

    print("[Langfuse] Tracing enabled.", flush=True)
    return client, callback_handler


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
        "read_file",
    ]

    missing_tools = [
        name for name in required_tools
        if name not in tool_map
    ]

    if missing_tools:
        raise RuntimeError(
            f"Missing required MCP tools: {missing_tools}"
        )

    async def read_csv_with_filesystem(state: AuditState):
        """
        Read the selected CSV through the official Filesystem MCP server.

        The returned file contents are deliberately discarded here. This
        prevents raw transaction rows from entering LangGraph state or
        Langfuse traces. The existing Pandas MCP tools then process the
        same local file path for the financial calculations.
        """
        file_path = str(Path(state["file_path"]).resolve())

        print(
            "[LangGraph] Reading CSV through Filesystem MCP...",
            flush=True,
        )

        # Do not pass the Langfuse RunnableConfig to this call: the tool
        # returns raw CSV contents, which must not be uploaded to Langfuse.
        file_contents = await tool_map["read_file"].ainvoke(
            {"path": file_path}
        )

        if file_contents is None:
            raise RuntimeError(
                "Filesystem MCP read_file returned no content."
            )

        print(
            "[Filesystem MCP] CSV file read successfully. "
            "Raw contents were not added to the trace.",
            flush=True,
        )

        # Only a safe status flag is stored in graph state.
        return {"filesystem_verified": True}

    async def run_mcp_tools(
        state: AuditState,
        config: RunnableConfig,
    ):
        """
        Execute all three MCP tools concurrently.

        The RunnableConfig carries the Langfuse callback handler and trace
        metadata from graph.ainvoke() into each nested MCP tool execution.
        """
        file_path = state["file_path"]

        print(
            "[LangGraph] Running three MCP tools concurrently...",
            flush=True,
        )

        start = time.time()

        expense_task = tool_map["analyze_expenses"].ainvoke(
            {"file_path": file_path},
            config=config,
        )

        duplicate_task = tool_map["detect_duplicates"].ainvoke(
            {"file_path": file_path},
            config=config,
        )

        monthly_task = tool_map["calculate_monthly_burn"].ainvoke(
            {"file_path": file_path},
            config=config,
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

    workflow.add_node(
        "read_csv_with_filesystem",
        read_csv_with_filesystem,
    )
    workflow.add_node("run_mcp_tools", run_mcp_tools)

    # First read/verify the CSV with Filesystem MCP, then run the
    # existing financial analysis tools concurrently.
    workflow.add_edge(START, "read_csv_with_filesystem")
    workflow.add_edge(
        "read_csv_with_filesystem",
        "run_mcp_tools",
    )
    workflow.add_edge("run_mcp_tools", END)

    return workflow.compile()


async def ask_agent(question: str, file_path: str):
    """Execute the LangGraph + MCP financial audit with optional Langfuse tracing."""
    start_time = time.time()
    langfuse_client = None

    try:
        print("[1/3] Connecting to MCP server...", flush=True)

        project_root = Path(__file__).resolve().parents[2]

        client = MultiServerMCPClient(
            {
                "expense_tools": {
                    "command": sys.executable,
                    "args": ["-m", "src.agent.mcp_server"],
                    "transport": "stdio",
                },
                "filesystem": {
                    # Windows requires cmd /c to launch npx as a subprocess.
                    "command": "cmd",
                    "args": [
                        "/c",
                        "npx",
                        "-y",
                        "@modelcontextprotocol/server-filesystem",
                        str(project_root),
                    ],
                    "transport": "stdio",
                },
            }
        )

        tools = await client.get_tools()

        tool_names = sorted(tool.name for tool in tools)
        financial_tool_names = {
            "analyze_expenses",
            "detect_duplicates",
            "calculate_monthly_burn",
        }
        filesystem_tool_names = {
            "read_file",
            "list_directory",
        }

        available_financial_tools = financial_tool_names.intersection(tool_names)
        available_filesystem_tools = filesystem_tool_names.intersection(tool_names)

        print(
            "[2/3] MCP servers connected.",
            flush=True,
        )
        print(
            f"[MCP] Total discovered tools: {len(tools)}",
            flush=True,
        )
        print(
            "[MCP] Financial tools: "
            + ", ".join(sorted(available_financial_tools)),
            flush=True,
        )
        print(
            "[MCP] Filesystem tools: "
            + ", ".join(sorted(available_filesystem_tools)),
            flush=True,
        )

        if not financial_tool_names.issubset(available_financial_tools):
            missing = financial_tool_names - available_financial_tools
            raise RuntimeError(
                f"Missing required financial MCP tools: {sorted(missing)}"
            )

        if "read_file" not in available_filesystem_tools:
            raise RuntimeError(
                "Filesystem MCP connected, but read_file was not discovered."
            )

        graph = await build_audit_graph(tools)

        print("[3/3] Starting LangGraph audit...", flush=True)

        langfuse_client, callback_handler = create_langfuse_tracing()

        # A unique session groups this audit's trace and its nested tool runs.
        session_id = f"expense-audit-{uuid.uuid4().hex[:12]}"

        graph_config = {
            "recursion_limit": 6,
            "run_name": "upi-expense-audit",
        }

        if callback_handler is not None:
            graph_config["callbacks"] = [callback_handler]
            graph_config["metadata"] = {
                "langfuse_session_id": session_id,
                "langfuse_tags": [
                    "upi-expense-auditor",
                    "financial-audit",
                    "mcp-tools",
                ],
                "audit_type": "csv_bank_statement",
            }

        result = await graph.ainvoke(
            {
                "file_path": file_path,
            },
            config=graph_config,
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

        if callback_handler is not None:
            print(
                f"[Langfuse] Session ID: {session_id}",
                flush=True,
            )
            print(
                "[Langfuse] Trace metadata and MCP tool callbacks submitted.",
                flush=True,
            )

        return report

    finally:
        # Flush buffered telemetry so short-lived runs send their traces.
        if langfuse_client is not None:
            try:
                langfuse_client.flush()
                print("[Langfuse] Trace data flushed.", flush=True)
            except Exception as error:
                print(
                    f"[Langfuse] Warning: could not flush trace data: {error}",
                    flush=True,
                )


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
