import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")


# Database configuration
DB_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "tomato.duckdb"
)


# Semantic layer configuration
SEMANTIC_PATH = (
    PROJECT_ROOT
    / "semantic"
    / "metrics.yaml"
)


# LLM configuration
LLM_API_KEY = os.getenv("GROQ_API_KEY")

LLM_MODEL = os.getenv(
    "LLM_MODEL",
    "openai/gpt-oss-120b"
)

LLM_BASE_URL = os.getenv(
    "LLM_BASE_URL",
    "https://api.groq.com/openai/v1"
)


# Runtime configuration
MAX_COMPLETION_TOKENS = 2048
MAX_RESULT_ROWS = 500
MAX_SQL_RETRIES = 1