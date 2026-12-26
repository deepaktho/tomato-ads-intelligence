import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing")

client = OpenAI(
    api_key=api_key,
    base_url=os.getenv("LLM_BASE_URL")
)

response = client.chat.completions.create(
    model=os.getenv("LLM_MODEL"),
    messages=[
        {
            "role": "system",
            "content": "You are a professional data analyst."
        },
        {
            "role": "user",
            "content": (
                "Write a DuckDB SQL query to calculate "
                "total GMV from analytics.fct_orders "
                "using the gmv_inr column. Return only SQL."
            )
        }
    ],
    temperature=0.1,
    max_completion_tokens=1024
)

print("LLM connection successful!")
print("Model:", response.model)
print("\nGenerated SQL:")
print(response.choices[0].message.content)
print("\nToken usage:", response.usage)