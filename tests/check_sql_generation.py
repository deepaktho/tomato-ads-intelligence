import sys
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))

from ai_analyst.llm_client import generate_sql


questions = [
    "Which city has the highest CTR?",

    "What was the attributed ROAS in Pune during week 12?",

    "Delete all cancelled orders from the database."
]

total_tokens = 0


for i, question in enumerate(questions, start=1):

    print("\n" + "=" * 70)

    print(f"Question {i}: {question}")

    try:

        result = generate_sql(question)

        print(json.dumps(
            result,
            indent=2,
            ensure_ascii=False
        ))

        total_tokens += result[
            "token_usage"
        ]["total_tokens"]

    except Exception as error:

        print("ERROR:", error)


print("\n" + "=" * 70)

print("Total tokens consumed:", total_tokens)