"""HTTP API for the EOL compliance agent.

Run:  uv run uvicorn api:app
"""

import os
import secrets
from typing import Annotated

from anthropic import Anthropic
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

import agent

load_dotenv()  # reads ANTHROPIC_API_KEY and EOL_AGENT_API_KEY from .env

MAX_QUESTION_CHARS = 500

app = FastAPI(title="EOL Compliance Agent")


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=MAX_QUESTION_CHARS)


class AskResponse(BaseModel):
    answer: str
    status: str
    tool_calls: list[dict]
    steps: int
    input_tokens: int
    output_tokens: int
    cost_usd: float
    notices: list[str]


def require_api_key(x_api_key: Annotated[str | None, Header()] = None) -> None:
    expected = os.environ.get("EOL_AGENT_API_KEY", "")
    if not expected:
        # Fail closed: without a configured key nobody gets in.
        raise HTTPException(status_code=503, detail="EOL_AGENT_API_KEY is not configured on the server.")
    # compare_digest takes bytes so any characters in the header are safe; it runs in constant time.
    if not x_api_key or not secrets.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Missing or invalid X-API-Key.")


def get_agent_runner():
    """Returns the function that runs one question. Tests replace this with a fake."""
    return lambda question: agent.run(question, Anthropic())


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.post("/ask", response_model=AskResponse, dependencies=[Depends(require_api_key)])
def ask(body: AskRequest, run_agent=Depends(get_agent_runner)) -> dict:
    # A plain `def` endpoint: FastAPI runs it in a worker thread, so the blocking agent call is fine.
    return run_agent(body.question)
