import os
import secrets
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import APIKeyHeader

from backend.agents.nl2sql import answer_question
from backend.agents.nl2sql import summarize
from backend.schemas import AskRequest, AskResponse, SummaryResponse

from backend.analytics.database import get_connection

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def verify_api_key(provided: str | None = Depends(api_key_header)) -> None:
    expected = os.environ.get("API_KEY")
    if not expected:
        raise HTTPException(status_code=503, detail="API_KEY is not configured on the server")
    if not provided or not secrets.compare_digest(provided.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.db = get_connection()
    yield
    app.state.db.close()

app = FastAPI(
    lifespan=lifespan,
    title="Sales Insights API",
    dependencies=[Depends(verify_api_key)],
)

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    return answer_question(request.question)

@app.get("/summary", response_model=SummaryResponse)
def summary() -> SummaryResponse:
    return summarize()
