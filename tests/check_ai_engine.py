import sys
import json

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))

from ai_analyst.engine import ask_question


questions = [

    "What was total GMV over the six months?",

    "What is the overall ROAS of Boost?",

    "Which city has the highest CTR?",

    "Which restaurant is performing best?"

]


for i, question in enumerate(questions, start=1):

    print("\n" + "=" * 70)

    print(f"Question {i}: {question}")

    result = ask_question(question)

    print(json.dumps(
        result,
        indent=2,
        ensure_ascii=False
    ))