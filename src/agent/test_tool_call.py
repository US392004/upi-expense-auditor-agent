
import asyncio

from src.config import llm
from src.agent.graph import build_agent


async def main():

    print("Creating agent...", flush=True)

    agent = await build_agent()

    print("Testing simple tool call...", flush=True)

    result = await agent.ainvoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": (
                        "Call the analyze_expenses tool using "
                        "data/sample_transactions.csv and report "
                        "the total expenses and income. "
                    ),
                }
            ]
        },
        config={"recursion_limit": 3},
    )

    print("\n===== RESULT =====")

    for message in result["messages"]:
        print("\nMessage type:", type(message).__name__)
        print("Content:", message.content)

        if hasattr(message, "tool_calls"):
            print("Tool calls:", message.tool_calls)


if __name__ == "__main__":
    asyncio.run(main())

