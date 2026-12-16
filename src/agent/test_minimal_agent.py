
import asyncio

from langchain.agents import create_agent
from langchain_ollama import ChatOllama
from langchain_core.tools import tool


llm = ChatOllama(
    model="qwen3:1.7b",
    base_url="http://localhost:11434",
    temperature=0,
    num_ctx=4096,
)


@tool
def calculate_total():
    """Calculate total expenses. Always call this tool when asked."""
    print(">>> calculate_total TOOL EXECUTED", flush=True)
    return {"total_expenses": 10977}


async def main():

    agent = create_agent(
        model=llm,
        tools=[calculate_total],
        system_prompt=(
            "You are a financial auditor. "
            "You MUST call calculate_total before answering. "
            "Never provide a financial value without calling the tool."
        ),
    )

    print("Invoking agent with forced tool request...", flush=True)

    result = await agent.ainvoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": (
                        "Call calculate_total now. "
                        "Do not answer until the tool has executed."
                    ),
                }
            ]
        },
        config={"recursion_limit": 6},
    )

    print("\n===== RESULT =====")

    for message in result["messages"]:
        print(type(message).__name__, message.content)

        if hasattr(message, "tool_calls"):
            print("Tool calls:", message.tool_calls)


if __name__ == "__main__":
    asyncio.run(main())
