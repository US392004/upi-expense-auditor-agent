
import os
from dotenv import load_dotenv
from langchain_ollama import ChatOllama

load_dotenv()

MODEL_NAME = "qwen3:1.7b"
MODEL_BASE_URL = "http://localhost:11434"

llm = ChatOllama(
    model=MODEL_NAME,
    base_url=MODEL_BASE_URL,
    temperature=0,
    num_ctx=4096,
)

LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY")
LANGFUSE_HOST = os.getenv(
    "LANGFUSE_HOST",
    "https://cloud.langfuse.com"
)

LANGFUSE_ENABLED = bool(
    LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY
)
