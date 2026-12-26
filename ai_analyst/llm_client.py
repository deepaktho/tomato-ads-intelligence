import json
from functools import lru_cache
import time
from openai import RateLimitError

from openai import OpenAI

from ai_analyst.config import (
    LLM_API_KEY,
    LLM_MODEL,
    LLM_BASE_URL,
    MAX_COMPLETION_TOKENS
)

from ai_analyst.prompts import build_system_prompt


@lru_cache(maxsize=1)
def get_client():

    if not LLM_API_KEY:
        raise ValueError("GROQ_API_KEY is missing")

    return OpenAI(
        api_key=LLM_API_KEY,
        base_url=LLM_BASE_URL,
        timeout=30.0,
        max_retries=0
    )


@lru_cache(maxsize=1)
def get_system_prompt():

    return build_system_prompt()

def call_llm_with_retry(client, **kwargs):

    max_attempts = 3

    for attempt in range(max_attempts):

        try:

            return client.chat.completions.create(
                **kwargs
            )

        except RateLimitError:

            if attempt == max_attempts - 1:
                raise

            wait_seconds = 60

            print(
                f"Rate limit reached. "
                f"Retrying in {wait_seconds} seconds..."
            )

            time.sleep(wait_seconds)


def generate_sql(question: str):

    if not question or not question.strip():
        raise ValueError("Question cannot be empty")

    client = get_client()

    response = call_llm_with_retry(
        client,
        model=LLM_MODEL,
        messages=[
            {
                "role": "system",
                "content": get_system_prompt()
            },
            {
                "role": "user",
                "content": question.strip()
            }
        ],
        temperature=0.1,
        max_completion_tokens=MAX_COMPLETION_TOKENS,
        response_format={
            "type": "json_object"
        }
    )

    content = response.choices[0].message.content

    if not content:
        raise ValueError("Empty response from LLM")

    result = json.loads(content)

    if not isinstance(result, dict):
        raise ValueError("Expected a JSON object")

    required_fields = [
        "action",
        "sql",
        "explanation",
        "metric",
        "unit",
        "value_column",
        "chart_type"
    ]

    for field in required_fields:

        if field not in result:
            raise ValueError(
                f"Missing response field: {field}"
            )

        if not isinstance(result[field], str):
            raise ValueError(
                f"Invalid field type: {field}"
            )

    valid_actions = {
        "query",
        "clarify",
        "refuse",
        "unsupported"
    }

    if result["action"] not in valid_actions:
        raise ValueError("Invalid LLM action")

    valid_charts = {
        "none",
        "bar",
        "line",
        "table"
    }

    if result["chart_type"] not in valid_charts:
        raise ValueError("Invalid chart type")

    if result["action"] == "query":

        if not result["sql"].strip():
            raise ValueError("Generated SQL is empty")

    else:

        result["sql"] = ""

    result["token_usage"] = {
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "total_tokens": response.usage.total_tokens
    }

    return result