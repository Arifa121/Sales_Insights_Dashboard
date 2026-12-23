from fastapi import FastAPI

from backend.agents.nl2sql import answer_question
from backend.agents.nl2sql import summarize
from backend.schemas import AskRequest, AskResponse, SummaryResponse
from contextlib import asynccontextmanager

from backend.analytics.database import get_connection

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.db = get_connection()
    yield
    app.state.db.close()

app = FastAPI(lifespan=lifespan, title="Sales Insights API")

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    return answer_question(request.question)

@app.get("/summary", response_model=SummaryResponse)
def summary() -> SummaryResponse:
    return summarize()
