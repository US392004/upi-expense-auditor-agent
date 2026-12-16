
import asyncio
import sys

from langchain_mcp_adapters.client import MultiServerMCPClient


async def main():
    print("Connecting to MCP server...", flush=True)

    client = MultiServerMCPClient(
        {
            "expense_tools": {
                "command": sys.executable,
                "args": ["-m", "src.agent.mcp_server"],
                "transport": "stdio",
            }
        }
    )

    try:
        tools = await asyncio.wait_for(
            client.get_tools(),
            timeout=30
        )

        print("\nMCP connection successful!", flush=True)
        print("Available tools:", flush=True)

        for tool in tools:
            print(f"- {tool.name}: {tool.description}", flush=True)

    except asyncio.TimeoutError:
        print("ERROR: MCP connection timed out after 30 seconds.")

    except Exception as error:
        print(f"MCP ERROR: {type(error).__name__}: {error}")


if __name__ == "__main__":
    asyncio.run(main())
