
import asyncio
import sys

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.agents import create_agent
from src.config import llm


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

    # Use only one MCP tool
    analyze_tool = next(
        tool for tool in tools
        if tool.name == "analyze_expenses"
    )

    print("Creating agent with one MCP tool...", flush=True)

    agent = create_agent(
        model=llm,
        tools=[analyze_tool],
        system_prompt=(
            "You are a financial auditor. "
            "You MUST call analyze_expenses before answering. "
            "Do not invent financial values."
        ),
    )

    print("Invoking agent...", flush=True)

    result = await agent.ainvoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": (
                        "Call analyze_expenses using "
                        "data/sample_transactions.csv. "
                        "Report total expenses and income."
                    ),
                }
            ]
        },
        config={"recursion_limit": 6},
    )

    print("\n===== FINAL RESULT =====")

    for message in result["messages"]:
        print("\n", type(message).__name__)
        print(message.content)

        if hasattr(message, "tool_calls"):
            print("Tool calls:", message.tool_calls)


if __name__ == "__main__":
    asyncio.run(main())
