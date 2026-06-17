import os
import re
import logging
from dotenv import load_dotenv

load_dotenv()

# Must be set before sentence_transformers is imported anywhere.
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
logging.getLogger("huggingface_hub").setLevel(logging.ERROR)

SQLITE_DB = os.getenv("SQLITE_DB", "northwind_core.db")
MODELS_DIR = os.getenv("MODELS_DIR", "./models")
PG_URI = os.getenv(
    "PG_URI",
    "postgresql://postgres:your_secure_password_here@localhost:5432/ecommerce_core",
)
OPENAI_ENDPOINT = os.getenv("OPENAI_ENDPOINT", "http://localhost:1234/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "llama-3.2-3b-instruct")
# Local providers (Ollama, LM Studio) accept any non-empty string as the API key.
# For OpenAI, set this to your real sk-... key in .env.
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "local")

DEFAULT_PROMPT = (
    "Find all orders placed by customers from 'Mexico' containing products under the 'Beverages' category. "
    "Return the customer company names, product titles, ordered item unit prices, and line quantities purchased."
)

# Compiled once at import time; used in both the SQL guardrail and fence extraction.
_WRITE_GUARD = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|REPLACE|CREATE)\b", re.IGNORECASE
)
_SQL_FENCE = re.compile(r"```(?:sql)?\s*([\s\S]*?)```", re.IGNORECASE)
