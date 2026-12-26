from typing import Union

from fastapi import FastAPI
from pydantic import BaseModel, Field

from ai_analyst.engine import ask_question


app = FastAPI(
    title="Tomato Ads AI Analyst",
    description=(
        "Natural-language advertising analytics "
        "powered by DuckDB and a semantic layer."
    ),
    version="1.0.0"
)


class AskRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=2000
    )


class AskResponse(BaseModel):

    answer: str

    value: Union[
        str,
        int,
        float,
        bool,
        None
    ] = None

    sql: str


@app.get("/")
def home():

    return {
        "name": "Tomato Ads AI Analyst",
        "version": "1.0.0",
        "status": "running",
        "documentation": "/docs",
        "ask_endpoint": "/api/ask"
    }


@app.get("/health")
def health():

    return {
        "status": "ok"
    }


@app.post(
    "/api/ask",
    response_model=AskResponse
)
def ask(request: AskRequest):

    result = ask_question(
        request.question
    )

    return AskResponse(
        answer=result["answer"],
        value=result["value"],
        sql=result["sql"]
    )