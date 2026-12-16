
from langchain_ollama import ChatOllama
from langchain_core.tools import tool


llm = ChatOllama(
    model="qwen3:1.7b",
    base_url="http://localhost:11434",
    temperature=0,
    num_ctx=4096,
)


@tool
def test_tool():
    """Return a simple test message."""
    return "Tool working successfully"


print("Testing Qwen3:1.7B tool calling...", flush=True)

model_with_tools = llm.bind_tools([test_tool])

print("Invoking model...", flush=True)

response = model_with_tools.invoke(
    "You must call test_tool now. Do not answer directly."
)

print("\n===== MODEL RESPONSE =====")
print("Content:", response.content)
print("Tool calls:", response.tool_calls)
