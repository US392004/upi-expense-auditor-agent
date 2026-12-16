
import asyncio
import sys

from langchain_mcp_adapters.client import MultiServerMCPClient


async def main():

    print("Connecting to MCP...", flush=True)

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

    print("MCP connected.", flush=True)

    analyze_tool = next(
        tool for tool in tools
        if tool.name == "analyze_expenses"
    )

    print("Calling analyze_expenses...", flush=True)

    result = await analyze_tool.ainvoke(
        {
            "file_path": "data/sample_transactions.csv"
        }
    )

    print("\n===== TOOL RESULT =====")
    print(result)


if __name__ == "__main__":
    asyncio.run(main())
